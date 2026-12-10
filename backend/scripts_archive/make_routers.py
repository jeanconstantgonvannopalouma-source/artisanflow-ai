import os

# 1. Router settings.py
settings_code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

router = APIRouter(prefix="/settings", tags=["Paramètres"])

DEFAULT_TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

class SettingsUpdateSchema(BaseModel):
    company_name: Optional[str] = None
    trade: Optional[str] = None
    hourly_rate_ht: Optional[float] = None
    margin_target_pct: Optional[float] = None
    default_vat_rate: Optional[float] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    siren: Optional[str] = None
    siret: Optional[str] = None
    rcs_city: Optional[str] = None
    vat_number: Optional[str] = None
    decennial_insurance_name: Optional[str] = None
    decennial_policy: Optional[str] = None
    decennial_coverage_area: Optional[str] = None
    bank_name: Optional[str] = None
    iban: Optional[str] = None
    bic: Optional[str] = None
    google_review_url: Optional[str] = None

@router.get("/")
def get_company_settings(tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT_ID
    query = text("""
        SELECT 
            id, tenant_id, company_name, 
            COALESCE(trade, 'Plomberie - Chauffage') as trade,
            COALESCE(hourly_rate_ht, CAST(hourly_rate_cents AS numeric) / 100.0, 65.0) as hourly_rate_ht,
            COALESCE(margin_target_pct, 35.0) as margin_target_pct,
            COALESCE(default_vat_rate, 10.0) as default_vat_rate,
            COALESCE(address, '') as address,
            COALESCE(phone, '') as phone,
            COALESCE(email, '') as email,
            COALESCE(siren, '') as siren,
            COALESCE(siret, '') as siret,
            COALESCE(rcs_city, 'Paris') as rcs_city,
            COALESCE(vat_number, '') as vat_number,
            COALESCE(decennial_insurance_name, 'AXA Pro') as decennial_insurance_name,
            COALESCE(decennial_policy, '') as decennial_policy,
            COALESCE(decennial_coverage_area, 'France') as decennial_coverage_area,
            COALESCE(bank_name, '') as bank_name,
            COALESCE(iban, '') as iban,
            COALESCE(bic, '') as bic,
            COALESCE(google_review_url, '') as google_review_url
        FROM company_settings 
        WHERE tenant_id = :tenant_id 
        LIMIT 1
    """)
    res = db.execute(query, {"tenant_id": tid}).mappings().first()
    if not res:
        return {
            "tenant_id": tid,
            "company_name": "Mon Entreprise Artisanale",
            "trade": "Plomberie - Chauffage",
            "hourly_rate_ht": 65.0,
            "margin_target_pct": 35.0,
            "default_vat_rate": 10.0,
            "address": "15 Rue des Artisans, 75011 Paris",
            "phone": "01 42 68 00 00",
            "email": "contact@artisanflow.fr",
            "siren": "921 458 712",
            "siret": "921 458 712 00018",
            "rcs_city": "Paris",
            "vat_number": "FR 32 921458712",
            "decennial_insurance_name": "AXA Assurances Pro",
            "decennial_policy": "POL-DEC-8849201",
            "decennial_coverage_area": "France Métropolitaine",
            "bank_name": "Crédit Agricole",
            "iban": "FR76 1820 6002 0001 2345 6789 012",
            "bic": "AGRIFRPP",
            "google_review_url": ""
        }
    d = dict(res)
    d["id"] = str(d["id"])
    d["tenant_id"] = str(d["tenant_id"])
    return d

@router.put("/")
@router.post("/")
def update_company_settings(payload: SettingsUpdateSchema, tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT_ID
    try:
        hr_cents = int(round((payload.hourly_rate_ht or 65.0) * 100))
        query = text("""
            INSERT INTO company_settings (
                tenant_id, company_name, trade, hourly_rate_ht, hourly_rate_cents,
                margin_target_pct, default_vat_rate, address, phone, email,
                siren, siret, rcs_city, vat_number,
                decennial_insurance_name, decennial_policy, decennial_coverage_area,
                bank_name, iban, bic, google_review_url, updated_at
            )
            VALUES (
                :tenant_id, :company_name, :trade, :hourly_rate_ht, :hourly_rate_cents,
                :margin_target_pct, :default_vat_rate, :address, :phone, :email,
                :siren, :siret, :rcs_city, :vat_number,
                :decennial_insurance_name, :decennial_policy, :decennial_coverage_area,
                :bank_name, :iban, :bic, :google_review_url, NOW()
            )
            ON CONFLICT (tenant_id) DO UPDATE SET
                company_name = COALESCE(:company_name, company_settings.company_name),
                trade = COALESCE(:trade, company_settings.trade),
                hourly_rate_ht = COALESCE(:hourly_rate_ht, company_settings.hourly_rate_ht),
                hourly_rate_cents = COALESCE(:hourly_rate_cents, company_settings.hourly_rate_cents),
                margin_target_pct = COALESCE(:margin_target_pct, company_settings.margin_target_pct),
                default_vat_rate = COALESCE(:default_vat_rate, company_settings.default_vat_rate),
                address = COALESCE(:address, company_settings.address),
                phone = COALESCE(:phone, company_settings.phone),
                email = COALESCE(:email, company_settings.email),
                siren = COALESCE(:siren, company_settings.siren),
                siret = COALESCE(:siret, company_settings.siret),
                rcs_city = COALESCE(:rcs_city, company_settings.rcs_city),
                vat_number = COALESCE(:vat_number, company_settings.vat_number),
                decennial_insurance_name = COALESCE(:decennial_insurance_name, company_settings.decennial_insurance_name),
                decennial_policy = COALESCE(:decennial_policy, company_settings.decennial_policy),
                decennial_coverage_area = COALESCE(:decennial_coverage_area, company_settings.decennial_coverage_area),
                bank_name = COALESCE(:bank_name, company_settings.bank_name),
                iban = COALESCE(:iban, company_settings.iban),
                bic = COALESCE(:bic, company_settings.bic),
                google_review_url = COALESCE(:google_review_url, company_settings.google_review_url),
                updated_at = NOW()
        """)
        db.execute(query, {
            "tenant_id": tid,
            "company_name": payload.company_name or "Mon Entreprise Artisanale",
            "trade": payload.trade or "Plomberie - Chauffage",
            "hourly_rate_ht": payload.hourly_rate_ht or 65.0,
            "hourly_rate_cents": hr_cents,
            "margin_target_pct": payload.margin_target_pct or 35.0,
            "default_vat_rate": payload.default_vat_rate or 10.0,
            "address": payload.address or "",
            "phone": payload.phone or "",
            "email": payload.email or "",
            "siren": payload.siren or "",
            "siret": payload.siret or "",
            "rcs_city": payload.rcs_city or "",
            "vat_number": payload.vat_number or "",
            "decennial_insurance_name": payload.decennial_insurance_name or "",
            "decennial_policy": payload.decennial_policy or "",
            "decennial_coverage_area": payload.decennial_coverage_area or "",
            "bank_name": payload.bank_name or "",
            "iban": payload.iban or "",
            "bic": payload.bic or "",
            "google_review_url": payload.google_review_url or ""
        })
        db.commit()
        return {"status": "success", "message": "Paramètres d'entreprise sauvegardés"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
'''

with open("app/routers/settings.py", "w", encoding="utf-8") as f:
    f.write(settings_code)
# 2. Router catalog.py
catalog_code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

router = APIRouter(prefix="/catalog", tags=["Catalogue"])

DEFAULT_TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

class CatalogItemSchema(BaseModel):
    reference: Optional[str] = "DIVERS"
    title: str
    description: Optional[str] = ""
    category: Optional[str] = "fourniture"
    unit: Optional[str] = "u"
    unit_price_ht: float
    cost_ht: Optional[float] = 0.0
    vat_rate: Optional[float] = 10.0

@router.get("/")
def get_catalog_items(tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT_ID
    try:
        query = text("""
            SELECT id, tenant_id, reference, title, description, category, unit,
                   unit_price_ht, cost_ht, vat_rate, created_at, updated_at
            FROM catalog_items
            WHERE tenant_id = :tenant_id
            ORDER BY category ASC, title ASC
        """)
        rows = db.execute(query, {"tenant_id": tid}).mappings().all()
        items = []
        for r in rows:
            d = dict(r)
            d["id"] = str(d["id"])
            d["tenant_id"] = str(d["tenant_id"])
            d["unit_price_ht"] = float(d.get("unit_price_ht") or 0.0)
            d["cost_ht"] = float(d.get("cost_ht") or 0.0)
            d["vat_rate"] = float(d.get("vat_rate") or 10.0)
            items.append(d)
        return items
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
@router.put("/{item_id}")
def update_catalog_item(item_id: str, payload: CatalogItemSchema, tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT_ID
    try:
        query = text("""
            UPDATE catalog_items
            SET reference = :reference,
                title = :title,
                description = :description,
                category = :category,
                unit = :unit,
                unit_price_ht = :unit_price_ht,
                cost_ht = :cost_ht,
                vat_rate = :vat_rate,
                updated_at = NOW()
            WHERE id = :id AND tenant_id = :tenant_id
        """)
        db.execute(query, {
            "id": item_id,
            "tenant_id": tid,
            "reference": payload.reference or "REF",
            "title": payload.title,
            "description": payload.description or "",
            "category": payload.category or "fourniture",
            "unit": payload.unit or "u",
            "unit_price_ht": payload.unit_price_ht,
            "cost_ht": payload.cost_ht or 0.0,
            "vat_rate": payload.vat_rate or 10.0
        })
        db.commit()
        return {"id": item_id, "status": "updated", "message": "Article mis à jour"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{item_id}")
def delete_catalog_item(item_id: str, tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT_ID
    try:
        db.execute(text("DELETE FROM catalog_items WHERE id = :id AND tenant_id = :tenant_id"), {"id": item_id, "tenant_id": tid})
        db.commit()
        return {"status": "deleted", "message": "Article supprimé"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
'''

with open("app/routers/catalog.py", "w", encoding="utf-8") as f:
    f.write(catalog_code)

print("✓ app/routers/settings.py et app/routers/catalog.py créés avec succès.")
