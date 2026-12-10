from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.models import Client, VerificationStatus
from app.schemas.client import ClientCreate, ClientResponse

router = APIRouter()

@router.get("/", response_model=List[ClientResponse])
def list_clients(
    tenant_id: UUID = Query(..., description="ID de l'entreprise"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    clients = db.query(Client).filter(
        Client.tenant_id == tenant_id,
        Client.deleted_at.is_(None)
    ).offset(skip).limit(limit).all()
    return clients
