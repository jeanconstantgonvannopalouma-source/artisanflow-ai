"""
ArtisanFlow AI - Routeur Param?tres de l'Entreprise (Settings)
Gestion du profil artisan, mentions l?gales obligatoires (SIRET, RCS, TVA),
assurance d?cennale (L.241-1 C.Assur), coordonn?es bancaires IBAN/BIC
et param?tres de rentabilit? (taux horaire, marge cible).
S?curis? multi-tenant avec validation de jeton JWT Supabase.
"""
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import get_db
from app.core.auth import get_current_tenant_id

router = APIRouter(prefix="/settings", tags=["Param?tres"])

DEFAULT_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

def get_tenant_company_info(db: Session, tenant_id: str = DEFAULT_TENANT) -> Dict[str, Any]:
    """
    Fonction utilitaire r?utilis?e par invoices.py, quotes.py, emails.py et documents.py.
    """
    tid = tenant_id or DEFAULT_TENANT
    try:
        res = db.execute(text("""
            SELECT
                company_name,
                COALESCE(trade, trade_type, 'Plomberie - Chauffage') as trade,
                COALESCE(hourly_rate_ht, CAST(hourly_rate_cents AS numeric) / 100.0, 65.0) as hourly_rate_ht,
                COALESCE(margin_target_pct, 35.0) as margin_target_pct,
                COALESCE(default_vat_rate, 10.0) as default_vat_rate,
                COALESCE(address, '15 Rue des Artisans, 75011 Paris') as address,
                COALESCE(phone, '01 42 68 00 00') as phone,
                COALESCE(email, 'contact@artisanflow.fr') as email,
                COALESCE(siren, '921 458 712') as siren,
                COALESCE(siret, '921 458 712 00018') as siret,
                COALESCE(rcs_city, 'Paris') as rcs_city,
                COALESCE(vat_number, 'FR 32 921458712') as vat_number,
                COALESCE(decennial_insurance_name, insurance_name, 'AXA Assurances Pro') as decennial_insurance_name,
                COALESCE(decennial_policy, insurance_policy, 'POL-DEC-8849201') as decennial_policy,
                COALESCE(decennial_coverage_area, 'France M?tropolitaine') as decennial_coverage_area,
                COALESCE(bank_name, 'Cr?dit Agricole') as bank_name,
                COALESCE(iban, 'FR76 1820 6002 0001 2345 6789 012') as iban,
                COALESCE(bic, 'AGRIFRPP') as bic,
                COALESCE(google_review_url, '') as google_review_url
            FROM company_settings
            WHERE tenant_id = :t
            LIMIT 1
        """), {"t": tid}).mappings().first()
        if res:
            return dict(res)
    except Exception:
        pass

    return {
        "company_name": "Dupont Chauffage & R?novation",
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
        "decennial_coverage_area": "France M?tropolitaine",
        "bank_name": "Cr?dit Agricole",
        "iban": "FR76 1820 6002 0001 2345 6789 012",
        "bic": "AGRIFRPP",
        "google_review_url": ""
    }

class SettingsUpdate(BaseModel):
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
def get_settings(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """R?cup?re les param?tres de l'entreprise pour le tenant connect?."""
    return get_tenant_company_info(db, tenant_id)

@router.put("/")
@router.post("/")
def save_settings(
    payload: SettingsUpdate,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Met ? jour les param?tres de l'entreprise (SIRET, Assurance d?cennale, IBAN/BIC).
    Acc?s strictement cloisonn? au tenant authentifi?.
    """
    hr_cents = int(round(payload.hourly_rate_ht * 100)) if payload.hourly_rate_ht is not None else None

    db.execute(text("""
        INSERT INTO company_settings (
            tenant_id, company_name, trade, trade_type, hourly_rate_ht, hourly_rate_cents,
            margin_target_pct, default_vat_rate, address, phone, email,
            siren, siret, rcs_city, vat_number,
            decennial_insurance_name, insurance_name,
            decennial_policy, insurance_policy,
            decennial_coverage_area,
            bank_name, iban, bic, google_review_url, updated_at
        )
        VALUES (
            :t, :cn, :tr, :tr, :hr, :hrc, :m, :vr, :addr, :ph, :em,
            :sn, :st, :rcs, :vat, :din, :din, :dp, :dp, :dca, :bn, :ib, :bic, :gru, NOW()
        )
        ON CONFLICT (tenant_id) DO UPDATE SET
            company_name = COALESCE(:cn, company_settings.company_name),
            trade = COALESCE(:tr, company_settings.trade),
            trade_type = COALESCE(:tr, company_settings.trade_type),
            hourly_rate_ht = COALESCE(:hr, company_settings.hourly_rate_ht),
            hourly_rate_cents = COALESCE(:hrc, company_settings.hourly_rate_cents),
            margin_target_pct = COALESCE(:m, company_settings.margin_target_pct),
            default_vat_rate = COALESCE(:vr, company_settings.default_vat_rate),
            address = COALESCE(:addr, company_settings.address),
            phone = COALESCE(:ph, company_settings.phone),
            email = COALESCE(:em, company_settings.email),
            siren = COALESCE(:sn, company_settings.siren),
            siret = COALESCE(:st, company_settings.siret),
            rcs_city = COALESCE(:rcs, company_settings.rcs_city),
            vat_number = COALESCE(:vat, company_settings.vat_number),
            decennial_insurance_name = COALESCE(:din, company_settings.decennial_insurance_name),
            insurance_name = COALESCE(:din, company_settings.insurance_name),
            decennial_policy = COALESCE(:dp, company_settings.decennial_policy),
            insurance_policy = COALESCE(:dp, company_settings.insurance_policy),
            decennial_coverage_area = COALESCE(:dca, company_settings.decennial_coverage_area),
            bank_name = COALESCE(:bn, company_settings.bank_name),
            iban = COALESCE(:ib, company_settings.iban),
            bic = COALESCE(:bic, company_settings.bic),
            google_review_url = COALESCE(:gru, company_settings.google_review_url),
            updated_at = NOW();
    """), {
        "t": tenant_id,
        "cn": payload.company_name,
        "tr": payload.trade,
        "hr": payload.hourly_rate_ht,
        "hrc": hr_cents,
        "m": payload.margin_target_pct,
        "vr": payload.default_vat_rate,
        "addr": payload.address,
        "ph": payload.phone,
        "em": payload.email,
        "sn": payload.siren,
        "st": payload.siret,
        "rcs": payload.rcs_city,
        "vat": payload.vat_number,
        "din": payload.decennial_insurance_name,
        "dp": payload.decennial_policy,
        "dca": payload.decennial_coverage_area,
        "bn": payload.bank_name,
        "ib": payload.iban,
        "bic": payload.bic,
        "gru": payload.google_review_url
    })
    db.commit()
    return {"status": "success", "message": "Param?tres d'entreprise sauvegard?s avec succ?s."}
