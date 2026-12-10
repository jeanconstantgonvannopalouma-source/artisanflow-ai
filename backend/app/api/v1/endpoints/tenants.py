from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models import Tenant, TenantSettings
from app.schemas.tenant import TenantCreate, TenantResponse

router = APIRouter()


@router.post("/", response_model=TenantResponse, status_code=201)
def create_tenant(
    tenant_in: TenantCreate,
    db: Session = Depends(get_db)
):
    """Crée une nouvelle entreprise (Tenant) et ses paramètres par défaut."""
    # Vérifier si le SIRET existe déjà
    existing = db.query(Tenant).filter(Tenant.siret == tenant_in.siret).first()
    if existing:
        raise HTTPException(status_code=400, detail="Une entreprise avec ce SIRET existe déjà.")

    # 1. Créer l'entreprise
    import_slug = tenant_in.company_name.lower().replace(" ", "-").replace(".", "")
    db_tenant = Tenant(
        company_name=tenant_in.company_name,
        siret=tenant_in.siret,
        address=tenant_in.address,
        postal_code=tenant_in.postal_code,
        city=tenant_in.city,
        phone=tenant_in.phone,
        email=tenant_in.email,
        import_email=f"{import_slug}@docs.artisanflow.app"
    )
    db.add(db_tenant)
    db.commit()
    db.refresh(db_tenant)

    # 2. Créer ses paramètres par défaut (TenantSettings)
    db_settings = TenantSettings(
        tenant_id=db_tenant.id,
        reminder_r1_delay=5,
        reminder_r2_delay=20,
        reminder_r3_delay=45
    )
    db.add(db_settings)
    db.commit()

    return db_tenant


@router.get("/", response_model=List[TenantResponse])
def list_tenants(db: Session = Depends(get_db)):
    """Liste toutes les entreprises enregistrées."""
    return db.query(Tenant).filter(Tenant.deleted_at.is_(None)).all()