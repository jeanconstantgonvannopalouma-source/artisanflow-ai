import uuid
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel, UUID4
from app.core.database import get_db
from app.models import Quote, QuoteStatus, Invoice, InvoiceStatus, Client, Tenant
from app.services.pdf_generator import generate_financial_pdf
from app.core.auth import get_current_tenant_id

logger = logging.getLogger(__name__)
router = APIRouter()

class UpdateQuoteStatusRequest(BaseModel):
    status: QuoteStatus

@router.get("", summary="Lister les devis d'un artisan")
def list_quotes(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    quotes = db.query(Quote).filter(Quote.tenant_id == tenant_id).order_by(Quote.created_at.desc()).all()
    results = []
    for q in quotes:
        client = db.query(Client).filter(Client.id == q.client_id).first()
        results.append({
            "id": str(q.id),
            "quote_number": q.quote_number,
            "client_name": client.company_name or f"{client.first_name or ''} {client.last_name or ''}".strip() if client else "Client Inconnu",
            "issue_date": q.issue_date.isoformat() if q.issue_date else None,
            "validity_date": q.validity_date.isoformat() if q.validity_date else None,
            "amount_ht": q.amount_ht_cents / 100.0,
            "amount_ttc": q.amount_ttc_cents / 100.0,
            "status": q.status.value if q.status else None
        })
    return results

@router.post("/{quote_id}/convert-to-invoice", summary="Workflow Artisan : Convertir un devis accepté en facture en 1 clic")
def convert_quote_to_invoice(quote_id: UUID4, db: Session = Depends(get_db)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis introuvable")

    # Mettre à jour le statut du devis
    quote.status = QuoteStatus.accepte

    # Générer le numéro de facture lié
    issue_date = datetime.now(timezone.utc).date()
    due_date = issue_date + timedelta(days=30)
    inv_num = f"FACT-{quote.quote_number.replace('DEV-', '').replace('DOC-', '')}"

    # Vérifier l'unicité
    existing_inv = db.query(Invoice).filter(Invoice.tenant_id == quote.tenant_id, Invoice.invoice_number == inv_num).first()
    if existing_inv:
        inv_num = f"{inv_num}-{uuid.uuid4().hex[:4].upper()}"

    invoice = Invoice(
        tenant_id=quote.tenant_id,
        client_id=quote.client_id,
        quote_id=quote.id,
        extraction_id=quote.extraction_id,
        invoice_number=inv_num,
        issue_date=issue_date,
        due_date=due_date,
        amount_ht_cents=quote.amount_ht_cents,
        vat_rate=quote.vat_rate,
        vat_amount_cents=quote.vat_amount_cents,
        amount_ttc_cents=quote.amount_ttc_cents,
        amount_paid_cents=0,
        amount_due_cents=quote.amount_ttc_cents,
        status=InvoiceStatus.emise
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)

    logger.info(f"Devis {quote.quote_number} converti avec succès en Facture {invoice.invoice_number}")

    return {
        "message": "Devis converti en facture avec succès",
        "quote_id": str(quote.id),
        "invoice_id": str(invoice.id),
        "invoice_number": invoice.invoice_number,
        "amount_ttc": invoice.amount_ttc_cents / 100.0,
        "due_date": invoice.due_date.isoformat()
    }

@router.get("/{quote_id}/pdf", summary="Télécharger le devis officiel en PDF")
def download_quote_pdf(quote_id: UUID4, db: Session = Depends(get_db)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis introuvable")

    client = db.query(Client).filter(Client.id == quote.client_id).first()
    tenant = db.query(Tenant).filter(Tenant.id == quote.tenant_id).first()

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
        "address": client.address or "Adresse d'intervention",
        "postal_code": client.postal_code or "",
        "city": client.city or "",
        "email": client.email or ""
    }

    pdf_bytes = generate_financial_pdf(
        doc_type="DEVIS",
        doc_number=quote.quote_number,
        issue_date=quote.issue_date.strftime("%d/%m/%Y") if quote.issue_date else datetime.now().strftime("%d/%m/%Y"),
        due_or_validity_date=quote.validity_date.strftime("%d/%m/%Y") if quote.validity_date else "30 jours",
        company_info=company_info,
        client_info=client_info,
        amount_ht=quote.amount_ht_cents / 100.0,
        amount_tva=quote.vat_amount_cents / 100.0,
        amount_ttc=quote.amount_ttc_cents / 100.0,
        tva_rate=float(quote.vat_rate)
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={quote.quote_number}.pdf"}
    )
