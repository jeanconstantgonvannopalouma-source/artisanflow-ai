"""
ArtisanFlow AI - Routeur Catalogue & Bibliothèque d'Ouvrages
Gestion des fournitures, matériaux, taux horaires et forfaits de pose BTP.
Importation / Exportation CSV compatible Excel avec calcul des marges.
Sécurisé multi-tenant avec validation de jeton JWT Supabase.
"""

import io
import csv
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import get_db
from app.core.auth import get_current_tenant_id

router = APIRouter(prefix="/catalog", tags=["Catalogue"])

MAX_CSV_SIZE_BYTES = 5 * 1024 * 1024  # 5 Mo


class CatalogItemCreate(BaseModel):
    reference: Optional[str] = None
    title: str
    description: Optional[str] = None
    category: Optional[str] = "Divers"
    unit: Optional[str] = "u"
    unit_price_ht: float
    cost_ht: Optional[float] = 0.0
    vat_rate: Optional[float] = 10.0


@router.get("/")
def get_catalog_items(
    category: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Récupère le catalogue d'articles du tenant connecté (+ articles modèles globaux si existants).
    """
    query = """
        SELECT id, tenant_id, reference, title, description, category, unit,
               unit_price_ht, cost_ht, vat_rate, created_at
        FROM catalog_items
        WHERE (tenant_id = :tenant_id OR tenant_id IS NULL)
    """
    params = {"tenant_id": tenant_id}

    if category and category.upper() != "ALL":
        query += " AND category = :category"
        params["category"] = category

    if q:
        query += " AND (title ILIKE :q OR reference ILIKE :q OR description ILIKE :q)"
        params["q"] = f"%{q}%"

    query += " ORDER BY category ASC, title ASC"
    rows = db.execute(text(query), params).mappings().all()

    items = []
    for r in rows:
        price_ht = float(r["unit_price_ht"] or 0.0)
        cost_ht = float(r["cost_ht"] or 0.0)
        margin_euro = round(price_ht - cost_ht, 2)
        margin_rate = round((margin_euro / price_ht * 100), 1) if price_ht > 0 else 0.0

        items.append({
            "id": str(r["id"]),
            "tenant_id": str(r["tenant_id"]) if r["tenant_id"] else tenant_id,
            "reference": r["reference"] or "",
            "title": r["title"] or "",
            "description": r["description"] or "",
            "category": r["category"] or "Divers",
            "unit": r["unit"] or "u",
            "unit_price_ht": price_ht,
            "price_ht": price_ht,
            "cost_ht": cost_ht,
            "margin_euro": margin_euro,
            "margin_rate": margin_rate,
            "vat_rate": float(r["vat_rate"] or 10.0),
            "created_at": str(r["created_at"]) if r["created_at"] else None
        })
    return items


@router.post("/")
def create_catalog_item(
    item: CatalogItemCreate,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Crée un article dans la bibliothèque personnelle du tenant authentifié."""
    item_id = str(uuid.uuid4())
    ref = item.reference or f"ART-{str(uuid.uuid4())[:6].upper()}"

    insert_sql = """
        INSERT INTO catalog_items (id, tenant_id, reference, title, description, category, unit, unit_price_ht, cost_ht, vat_rate)
        VALUES (:id, :tenant_id, :reference, :title, :description, :category, :unit, :unit_price_ht, :cost_ht, :vat_rate)
    """
    db.execute(text(insert_sql), {
        "id": item_id,
        "tenant_id": tenant_id,
        "reference": ref,
        "title": item.title,
        "description": item.description or "",
        "category": item.category or "Divers",
        "unit": item.unit or "u",
        "unit_price_ht": item.unit_price_ht,
        "cost_ht": item.cost_ht or 0.0,
        "vat_rate": item.vat_rate or 10.0
    })
    db.commit()

    price_ht = float(item.unit_price_ht)
    cost_ht = float(item.cost_ht or 0.0)
    margin_euro = round(price_ht - cost_ht, 2)
    margin_rate = round((margin_euro / price_ht * 100), 1) if price_ht > 0 else 0.0

    return {
        "id": item_id,
        "reference": ref,
        "title": item.title,
        "category": item.category,
        "unit": item.unit,
        "unit_price_ht": price_ht,
        "price_ht": price_ht,
        "cost_ht": cost_ht,
        "margin_euro": margin_euro,
        "margin_rate": margin_rate,
        "vat_rate": item.vat_rate
    }


@router.post("/import-csv")
async def import_catalog_csv(
    file: UploadFile = File(...),
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Importe un catalogue BTP depuis un fichier CSV dans l'espace de l'artisan."""
    content = await file.read()

    if len(content) > MAX_CSV_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Le fichier CSV dépasse la limite maximale autorisée de 5 Mo."
        )

    # Détection encodage
    try:
        decoded = content.decode("utf-8")
    except UnicodeDecodeError:
        decoded = content.decode("latin-1", errors="ignore")

    # Détection séparateur (; ou ,)
    first_line = decoded.splitlines()[0] if decoded.splitlines() else ""
    delimiter = ";" if ";" in first_line else ","

    reader = csv.DictReader(io.StringIO(decoded), delimiter=delimiter)
    imported_count = 0

    insert_sql = text("""
        INSERT INTO catalog_items (id, tenant_id, reference, title, description, category, unit, unit_price_ht, cost_ht, vat_rate)
        VALUES (:id, :tenant_id, :reference, :title, :description, :category, :unit, :unit_price_ht, :cost_ht, :vat_rate)
    """)

    for row in reader:
        if imported_count >= 2000:
            break  # Protection contre les fichiers géants

        # Normalisation des clés
        norm_row = {k.lower().strip().replace(" ", "_"): v for k, v in row.items() if k}
        
        title = norm_row.get("designation") or norm_row.get("title") or norm_row.get("titre") or norm_row.get("nom")
        if not title or not title.strip():
            continue

        ref = norm_row.get("reference") or norm_row.get("ref") or f"IMP-{str(uuid.uuid4())[:6].upper()}"
        desc = norm_row.get("description") or ""
        cat = norm_row.get("category") or norm_row.get("categorie") or "Fournitures & Pose"
        unit = norm_row.get("unit") or norm_row.get("unite") or "u"
        
        def clean_float(val, default=0.0):
            if not val:
                return default
            try:
                return float(str(val).replace("€", "").replace(" ", "").replace(",", ".").strip())
            except Exception:
                return default

        price_ht = clean_float(norm_row.get("prix_vente_ht") or norm_row.get("unit_price_ht") or norm_row.get("prix_ht") or norm_row.get("pu_ht"), 0.0)
        cost_ht = clean_float(norm_row.get("prix_achat_ht") or norm_row.get("cost_ht") or norm_row.get("cout_ht"), 0.0)
        vat_rate = clean_float(norm_row.get("tva") or norm_row.get("vat_rate") or norm_row.get("taux_tva"), 10.0)

        db.execute(insert_sql, {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "reference": ref.strip(),
            "title": title.strip(),
            "description": desc.strip(),
            "category": cat.strip(),
            "unit": unit.strip().lower(),
            "unit_price_ht": price_ht,
            "cost_ht": cost_ht,
            "vat_rate": vat_rate
        })
        imported_count += 1

    db.commit()
    return {"status": "success", "imported_count": imported_count}


@router.get("/export-csv")
def export_catalog_csv(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Exporte la bibliothèque d'ouvrages du tenant au format CSV compatible Excel."""
    rows = db.execute(
        text("SELECT reference, title, description, category, unit, unit_price_ht, cost_ht, vat_rate FROM catalog_items WHERE tenant_id = :t OR tenant_id IS NULL ORDER BY category, title"),
        {"t": tenant_id}
    ).mappings().all()

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Reference", "Designation", "Description", "Categorie", "Unite", "Prix_Vente_HT", "Prix_Achat_HT", "Taux_TVA"])

    for r in rows:
        writer.writerow([
            r["reference"] or "",
            r["title"] or "",
            r["description"] or "",
            r["category"] or "Divers",
            r["unit"] or "u",
            f"{float(r['unit_price_ht'] or 0.0):.2f}",
            f"{float(r['cost_ht'] or 0.0):.2f}",
            f"{float(r['vat_rate'] or 10.0):.1f}"
        ])

    csv_data = "\ufeff" + output.getvalue()
    return Response(
        content=csv_data.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=catalogue_btp_artisanflow.csv"}
    )


@router.delete("/{item_id}")
def delete_catalog_item(
    item_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Supprime un article (strictement limité aux articles appartenant au tenant)."""
    result = db.execute(
        text("DELETE FROM catalog_items WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": item_id, "tenant_id": tenant_id}
    )
    db.commit()

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article introuvable dans votre catalogue ou non autorisé à la suppression."
        )

    return {"status": "success", "deleted_id": item_id}