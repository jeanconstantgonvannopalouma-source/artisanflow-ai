from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from uuid import UUID
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel
from app.database import get_db
from app.models import Client, Invoice, Quote, Intervention
from app.core.auth import get_current_tenant_id

router = APIRouter(prefix="/clients", tags=["Clients 360"])

class ClientCreatePayload(BaseModel):
    name: str
    client_type: Optional[str] = "particulier"
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    city: Optional[str] = None
    siret: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[list] = None

class ClientUpdatePayload(BaseModel):
    name: Optional[str] = None
    client_type: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    city: Optional[str] = None
    siret: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[list] = None

def is_invoice_paid(inv) -> bool:
    if hasattr(inv, "is_paid") and inv.is_paid is not None:
        return bool(inv.is_paid)
    st = str(getattr(inv, "status", "")).lower()
    return st in ["payee", "payée", "paid"]

@router.get("/")
def get_clients(
    tenant_id: str = Depends(get_current_tenant_id),
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    try:
        query = db.query(Client).filter(Client.tenant_id == tenant_id, Client.is_archived == False)
        if search:
            query = query.filter(Client.name.ilike(f"%{search}%"))
        clients = query.order_by(desc(Client.created_at)).all()
    except Exception as e:
        print(f"Erreur SQL clients: {e}")
        return []
    
    results = []
    for c in clients:
        c_name = c.name or c.company_name or f"{c.first_name or ''} {c.last_name or ''}".strip() or "Client Inconnu"
        try:
            invoices = db.query(Invoice).filter(Invoice.client_id == c.id, Invoice.tenant_id == tenant_id).all()
        except Exception:
            invoices = []
            
        try:
            quotes = db.query(Quote).filter(Quote.client_id == c.id, Quote.tenant_id == tenant_id).all()
        except Exception:
            quotes = []
            
        total_invoiced = 0.0
        total_paid = 0.0
        unpaid = 0.0
        for inv in invoices:
            amount = float(inv.total_ttc or (inv.amount_ttc_cents / 100.0 if inv.amount_ttc_cents else 0.0) or 0.0)
            total_invoiced += amount
            if is_invoice_paid(inv):
                total_paid += amount
            else:
                unpaid += amount
                
        results.append({
            "id": str(c.id),
            "name": str(c_name),
            "company_name": c.company_name,
            "first_name": c.first_name,
            "last_name": c.last_name,
            "email": c.email,
            "phone": c.phone,
            "address": c.address,
            "postal_code": c.postal_code,
            "city": c.city,
            "siret": c.siret,
            "notes": c.notes,
            "tags": c.tags or [],
            "client_type": c.client_type or "particulier",
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "invoices_count": len(invoices),
            "quotes_count": len(quotes),
            "total_invoiced": round(total_invoiced, 2),
            "total_paid": round(total_paid, 2),
            "unpaid_total": round(unpaid, 2)
        })
    return results

@router.get("/{client_id}")
def get_client_360(
    client_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    client = db.query(Client).filter(Client.id == client_id, Client.tenant_id == tenant_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")
        
    quotes = db.query(Quote).filter(Quote.client_id == client.id, Quote.tenant_id == tenant_id).order_by(desc(Quote.created_at)).all()
    invoices = db.query(Invoice).filter(Invoice.client_id == client.id, Invoice.tenant_id == tenant_id).order_by(desc(Invoice.created_at)).all()
    interventions = db.query(Intervention).filter(Intervention.client_id == client.id, Intervention.tenant_id == tenant_id).order_by(desc(Intervention.scheduled_date)).all()
    
    total_invoiced = 0.0
    total_paid = 0.0
    unpaid = 0.0
    
    serialized_invoices = []
    for inv in invoices:
        amount = float(inv.total_ttc or (inv.amount_ttc_cents / 100.0 if inv.amount_ttc_cents else 0.0) or 0.0)
        paid = is_invoice_paid(inv)
        total_invoiced += amount
        if paid:
            total_paid += amount
        else:
            unpaid += amount
        serialized_invoices.append({
            "id": str(inv.id),
            "number": inv.number or inv.invoice_number or "FAC-2026",
            "date": inv.issue_date.isoformat() if inv.issue_date else (inv.created_at.strftime("%Y-%m-%d") if inv.created_at else None),
            "due_date": inv.due_date.isoformat() if inv.due_date else None,
            "total_ttc": round(amount, 2),
            "is_paid": paid,
            "status": inv.status
        })
        
    serialized_quotes = []
    for q in quotes:
        amount = float(q.total_ttc or (q.amount_ttc_cents / 100.0 if q.amount_ttc_cents else 0.0) or 0.0)
        serialized_quotes.append({
            "id": str(q.id),
            "number": q.number or q.quote_number or "DEV-2026",
            "date": q.issue_date.isoformat() if q.issue_date else (q.created_at.strftime("%Y-%m-%d") if q.created_at else None),
            "total_ttc": round(amount, 2),
            "status": q.status,
            "signed_at": q.signed_at.isoformat() if q.signed_at else None
        })
        
    serialized_interventions = []
    for it in interventions:
        serialized_interventions.append({
            "id": str(it.id),
            "title": it.title or "Intervention Chantier",
            "intervention_type": it.intervention_type,
            "scheduled_date": it.scheduled_date.isoformat() if it.scheduled_date else None,
            "scheduled_time": it.scheduled_time,
            "status": it.status,
            "notes": it.notes
        })
        
    c_name = client.name or client.company_name or f"{client.first_name or ''} {client.last_name or ''}".strip() or "Client Inconnu"
    return {
        "client": {
            "id": str(client.id),
            "name": str(c_name),
            "company_name": client.company_name,
            "first_name": client.first_name,
            "last_name": client.last_name,
            "email": client.email,
            "phone": client.phone,
            "address": client.address,
            "postal_code": client.postal_code,
            "city": client.city,
            "siret": client.siret,
            "notes": client.notes,
            "tags": client.tags or [],
            "client_type": client.client_type or "particulier",
            "created_at": client.created_at.isoformat() if client.created_at else None,
            "financial_summary": {
                "total_invoiced": round(total_invoiced, 2),
                "total_paid": round(total_paid, 2),
                "unpaid_total": round(unpaid, 2),
                "invoices_count": len(invoices),
                "quotes_count": len(quotes),
                "interventions_count": len(interventions)
            }
        },
        "quotes": serialized_quotes,
        "invoices": serialized_invoices,
        "interventions": serialized_interventions
    }

@router.post("/")
def create_client(
    payload: ClientCreatePayload,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    new_client = Client(
        tenant_id=tenant_id,
        name=payload.name,
        client_type=payload.client_type or "particulier",
        first_name=payload.first_name,
        last_name=payload.last_name,
        company_name=payload.company_name,
        email=payload.email,
        phone=payload.phone,
        address=payload.address,
        postal_code=payload.postal_code,
        city=payload.city,
        siret=payload.siret,
        notes=payload.notes,
        tags=payload.tags or []
    )
    db.add(new_client)
    db.commit()
    db.refresh(new_client)
    return {"status": "success", "client_id": str(new_client.id), "name": new_client.name}

@router.put("/{client_id}")
def update_client(
    client_id: str,
    payload: ClientUpdatePayload,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    client = db.query(Client).filter(Client.id == client_id, Client.tenant_id == tenant_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")
        
    if payload.name is not None:
        client.name = payload.name
    if payload.client_type is not None:
        client.client_type = payload.client_type
    if payload.first_name is not None:
        client.first_name = payload.first_name
    if payload.last_name is not None:
        client.last_name = payload.last_name
    if payload.company_name is not None:
        client.company_name = payload.company_name
    if payload.email is not None:
        client.email = payload.email
    if payload.phone is not None:
        client.phone = payload.phone
    if payload.address is not None:
        client.address = payload.address
    if payload.postal_code is not None:
        client.postal_code = payload.postal_code
    if payload.city is not None:
        client.city = payload.city
    if payload.siret is not None:
        client.siret = payload.siret
    if payload.notes is not None:
        client.notes = payload.notes
    if payload.tags is not None:
        client.tags = payload.tags
    client.updated_at = datetime.utcnow()
    db.commit()
    return {"status": "success"}

@router.delete("/{client_id}")
def delete_client(
    client_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    client = db.query(Client).filter(Client.id == client_id, Client.tenant_id == tenant_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")
    client.is_archived = True
    client.updated_at = datetime.utcnow()
    db.commit()
    return {"status": "success", "message": "Client archivé"}
