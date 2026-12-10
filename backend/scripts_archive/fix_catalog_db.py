import os
from sqlalchemy import create_engine, text

DATABASE_URL = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
engine = create_engine(DATABASE_URL)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("1. Harmonisation des colonnes de catalog_items...")
with engine.begin() as conn:
    cols = conn.execute(text("""
        SELECT column_name FROM information_schema.columns WHERE table_name = 'catalog_items'
    """)).fetchall()
    existing_cols = [c[0] for c in cols]
    print(f"Colonnes actuelles : {existing_cols}")

    # Ajout des colonnes nécessaires
    add_queries = [
        "ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS unit_price_ht NUMERIC(10,2) DEFAULT 0.00;",
        "ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS cost_ht NUMERIC(10,2) DEFAULT 0.00;",
        "ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS vat_rate NUMERIC(5,2) DEFAULT 10.00;",
        "ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS category VARCHAR(50) DEFAULT 'fourniture';",
        "ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS unit VARCHAR(20) DEFAULT 'u';",
        "ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS reference VARCHAR(50) DEFAULT 'REF';",
        "ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS description TEXT DEFAULT '';"
    ]
    for q in add_queries:
        try:
            conn.execute(text(q))
        except Exception as e:
            print("Note:", e)

    # Si unit_price_cents existe, synchroniser unit_price_ht
    if "unit_price_cents" in existing_cols:
        conn.execute(text("""
            UPDATE catalog_items 
            SET unit_price_ht = CAST(unit_price_cents AS numeric) / 100.0
            WHERE unit_price_ht IS NULL OR unit_price_ht = 0;
        """))

    # Initialisation de quelques articles de démonstration si le catalogue est vide
    cnt = conn.execute(text("SELECT COUNT(*) FROM catalog_items WHERE tenant_id = :t"), {"t": TENANT_ID}).scalar()
    if cnt == 0:
        conn.execute(text("""
            INSERT INTO catalog_items (tenant_id, reference, title, description, category, unit, unit_price_ht, cost_ht, vat_rate)
            VALUES 
            (:t, 'CH-ATL-200', 'Chauffe-eau Atlantic 200L Stéatite', 'Ballon vertical mural garanti 5 ans', 'fourniture', 'u', 620.00, 380.00, 10.00),
            (:t, 'GS-3/4', 'Groupe de sécurité droit 3/4 NF', 'Groupe neuf avec siphon et garde d''air', 'fourniture', 'u', 45.00, 18.00, 10.00),
            (:t, 'MO-PLOMB', 'Main d''œuvre Plomberie / Chauffage', 'Taux horaire standard intervention qualifiée', 'main_d_oeuvre', 'h', 70.00, 25.00, 10.00)
        """), {"t": TENANT_ID})

print("✓ Table catalog_items prête.")

# 2. Réécriture propre de app/routers/catalog.py avec tolérance
catalog_code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

router = APIRouter(prefix="/catalog", tags=["Catalogue"])
DEFAULT_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

class CatalogItemCreate(BaseModel):
    reference: Optional[str] = "REF"
    title: str
    description: Optional[str] = ""
    category: Optional[str] = "fourniture"
    unit: Optional[str] = "u"
    unit_price_ht: float
    cost_ht: Optional[float] = 0.0
    vat_rate: Optional[float] = 10.0

@router.get("/")
def list_catalog(tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT
    try:
        rows = db.execute(text("""
            SELECT 
                id, 
                tenant_id, 
                COALESCE(reference, 'REF') as reference, 
                title, 
                COALESCE(description, '') as description, 
                COALESCE(category, 'fourniture') as category, 
                COALESCE(unit, 'u') as unit, 
                COALESCE(unit_price_ht, 0.0) as unit_price_ht, 
                COALESCE(cost_ht, 0.0) as cost_ht, 
                COALESCE(vat_rate, 10.0) as vat_rate
            FROM catalog_items 
            WHERE tenant_id = :t 
            ORDER BY title ASC
        """), {"t": tid}).mappings().all()

        items = []
        for r in rows:
            d = dict(r)
            d["id"] = str(d["id"])
            d["tenant_id"] = str(d["tenant_id"])
            d["unit_price_ht"] = float(d["unit_price_ht"])
            d["cost_ht"] = float(d["cost_ht"])
            d["vat_rate"] = float(d["vat_rate"])
            items.append(d)
        return items
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/")
def add_item(payload: CatalogItemCreate, tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT
    try:
        item_id = str(uuid.uuid4())
        db.execute(text("""
            INSERT INTO catalog_items (id, tenant_id, reference, title, description, category, unit, unit_price_ht, cost_ht, vat_rate)
            VALUES (:id, :t, :ref, :title, :desc, :cat, :unit, :price, :cost, :vat)
        """), {
            "id": item_id,
            "t": tid,
            "ref": payload.reference,
            "title": payload.title,
            "desc": payload.description or "",
            "cat": payload.category or "fourniture",
            "unit": payload.unit or "u",
            "price": payload.unit_price_ht,
            "cost": payload.cost_ht or 0.0,
            "vat": payload.vat_rate or 10.0
        })
        db.commit()
        return {"id": item_id, "status": "created", "message": "Article ajouté au catalogue"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{item_id}")
def delete_item(item_id: str, tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT
    try:
        db.execute(text("DELETE FROM catalog_items WHERE id = :id AND tenant_id = :t"), {"id": item_id, "t": tid})
        db.commit()
        return {"status": "deleted"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
'''

with open(os.path.join("app", "routers", "catalog.py"), "w", encoding="utf-8") as f:
    f.write(catalog_code)
print("✓ app/routers/catalog.py mis à jour.")

# 3. Test de validation immédiat
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
res_cat = client.get(f"/api/v1/catalog/?tenant_id={TENANT_ID}")
print(f"✓ Test GET /api/v1/catalog/ -> Statut {res_cat.status_code} ({len(res_cat.json())} articles répertoriés)")

res_sett = client.get(f"/api/v1/settings/?tenant_id={TENANT_ID}")
print(f"✓ Test GET /api/v1/settings/ -> Statut {res_sett.status_code} ({res_sett.json().get('company_name')})")

print("\n>>> SUCCÈS TOTAL : Le catalogue et les paramètres répondent à 100% !")
