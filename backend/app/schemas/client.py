from pydantic import BaseModel, ConfigDict, EmailStr
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from app.models import ClientType, VerificationStatus


# --- SCHÉMAS CLIENT ---

class ClientBase(BaseModel):
    client_type: ClientType
    company_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    city: Optional[str] = None
    siret: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class ClientCreate(ClientBase):
    tenant_id: UUID


class ClientUpdate(BaseModel):
    company_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    city: Optional[str] = None
    siret: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None
    is_archived: Optional[bool] = None


class ClientResponse(ClientBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    verification_status: VerificationStatus
    is_archived: bool
    created_at: datetime
    updated_at: datetime