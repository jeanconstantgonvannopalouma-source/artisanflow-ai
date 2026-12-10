import uuid
import logging
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel, UUID4
from app.core.database import get_db
from app.models import Invoice, InvoiceStatus, Client, Tenant
from app.services.pdf_generator import generate_financial_pdf

logger = logging.getLogger(__name__)
router = APIRouter()

class PayInvoiceRequest(BaseModel):
    amount_paid_cents: int

@router.get("", summary="Lister les factures d'un artisan")
def list_invoices(
    tenant_id: UUID4 = Query(...),
    status_filter: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Invoice).filter(Invoice.tenant_id == tenant_id)
    if status_filter:
        query = query.filter(Invoice.status == status_filter)
    
    invoices = query.order_by(Invoice.created_at.desc()).all()
    results = []
    for inv in invoices:
        client = db.query(Client).filter(Client.id == inv.client_id).first()
        client_name = client.company_name or f"{client.first_name or ''} {client.last_name or ''}".strip() if client else "Client Inconnu"
        results.append({
            "id": str(inv.id),
            "invoice_number": inv.invoice_number,
            "client_name": client_name,
            "issue_date": inv.issue_date.isoformat() if inv.issue_date else None,
            "due_date": inv.due_date.isoformat() if inv.due_date else None,
            "amount_ht": inv.amount_ht_cents / 100.0,
            "amount_ttc": inv.amount_ttc_cents / 100.0,
            "amount_paid": inv.amount_paid_cents / 100.0,
            "amount_due": inv.amount_due_cents / 100.0,
            "status": inv.status.value if inv.status else None
        })
    return results

@router.get("/{invoice_id}", summary="Détails d'une facture")
def get_invoice(invoice_id: UUID4, db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    
    client = db.query(Client).filter(Client.id == inv.client_id).first()
    return {
        "id": str(inv.id),
        "invoice_number": inv.invoice_number,
        "client_name": client.company_name if client else "Client Inconnu",
        "client_email": client.email if client else None,
        "amount_ht": inv.amount_ht_cents / 100.0,
        "vat_amount": inv.vat_amount_cents / 100.0,
        "amount_ttc": inv.amount_ttc_cents / 100.0,
        "amount_paid": inv.amount_paid_cents / 100.0,
        "amount_due": inv.amount_due_cents / 100.0,
        "status": inv.status.value,
        "issue_date": inv.issue_date.isoformat(),
        "due_date": inv.due_date.isoformat()
    }

@router.post("/{invoice_id}/pay", summary="Enregistrer un paiement sur une facture")
def pay_invoice(invoice_id: UUID4, payload: PayInvoiceRequest, db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable")

    inv.amount_paid_cents += payload.amount_paid_cents
    inv.amount_due_cents = max(0, inv.amount_ttc_cents - inv.amount_paid_cents)

    if inv.amount_due_cents == 0:
        inv.status = InvoiceStatus.payee
    else:
        inv.status = InvoiceStatus.partiellement_payee

    db.commit()
    db.refresh(inv)

    return {
        "message": "Paiement enregistré",
        "invoice_id": str(inv.id),
        "status": inv.status.value,
        "amount_due_cents": inv.amount_due_cents
    }

@router.get("/{invoice_id}/pdf", summary="Télécharger la facture officielle en PDF")
def download_invoice_pdf(invoice_id: UUID4, db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable")

    client = db.query(Client).filter(Client.id == inv.client_id).first()
    tenant = db.query(Tenant).filter(Tenant.id == inv.tenant_id).first()

    company_info = {
        "name": getattr(tenant, "name", "Marc Plomberie Chauffage SARL"),
        "address": "Zone Artisanale des Moulins",
        "postal_code": "75011",
        "city": "Paris",
        "siret": "849 321 456 00018",
        "email": "contact@marc-plomberie.fr",
        "phone": "06 12 34 56 78"
    }

    client_info = {
        "name": client.company_name or f"{client.first_name or ''} {client.last_name or ''}".strip() if client else "Client Particulier",
        "address": client.address or "Adresse de facturation",
        "postal_code": client.postal_code or "",
        "city": client.city or "",
        "email": client.email or ""
    }

    pdf_bytes = generate_financial_pdf(
        doc_type="FACTURE",
        doc_number=inv.invoice_number,
        issue_date=inv.issue_date.strftime("%d/%m/%Y") if inv.issue_date else datetime.now().strftime("%d/%m/%Y"),
        due_or_validity_date=inv.due_date.strftime("%d/%m/%Y") if inv.due_date else "30 jours",
        company_info=company_info,
        client_info=client_info,
        amount_ht=inv.amount_ht_cents / 100.0,
        amount_tva=inv.vat_amount_cents / 100.0,
        amount_ttc=inv.amount_ttc_cents / 100.0,
        tva_rate=float(inv.vat_rate)
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={inv.invoice_number}.pdf"}
    )
