"""
ArtisanFlow AI - Routeur Factures (Invoices)
Gestion complète du cycle de facturation BTP : liste des factures,
génération de la facture de solde avec déduction automatique d'acompte (30%),
encaissement/marquage payé, export PDF facture, export XML Factur-X 2027 et Cerfa TVA réduite (10% / 5.5%).
Sécurisé multi-tenant avec validation de jeton JWT Supabase.
"""
import io
import json
import uuid
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.core.auth import get_current_tenant_id
from app.services.pdf_generator import PDFGenerator
from app.services.facturx import generate_facturx_xml

router = APIRouter(prefix="/invoices", tags=["Invoices"])


@router.get("/")
def get_invoices(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Liste toutes les factures appartenant strictement au tenant connecté."""
    try:
        rows = db.execute(
            text("SELECT * FROM invoices WHERE tenant_id = :t ORDER BY created_at DESC"),
            {"t": tenant_id}
        ).mappings().all()

        invoices_list = []
        for r in rows:
            d = dict(r)
            d["id"] = str(d["id"])
            d["tenant_id"] = str(d["tenant_id"])
            if d.get("client_id"):
                d["client_id"] = str(d["client_id"])
            if d.get("quote_id"):
                d["quote_id"] = str(d["quote_id"])
            if d.get("issue_date") and isinstance(d["issue_date"], (date, datetime)):
                d["issue_date"] = str(d["issue_date"])
            if d.get("due_date") and isinstance(d["due_date"], (date, datetime)):
                d["due_date"] = str(d["due_date"])
            if d.get("created_at") and isinstance(d["created_at"], (date, datetime)):
                d["created_at"] = d["created_at"].isoformat()
            invoices_list.append(d)
        return invoices_list
    except Exception as e:
        import logging
        logging.getLogger("artisanflow.invoices").error(f"Erreur get_invoices: {e}")
        raise HTTPException(status_code=500, detail="Une erreur interne est survenue lors de la récupération des factures.")


@router.post("/from-quote/{quote_id}")
def create_final_invoice_from_quote(
    quote_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Génère la facture finale de solde pour un devis signé du tenant :
    - Reprend les prestations complètes du devis
    - Déduit automatiquement l'acompte 30% perçu (FAC-AC30-XXX)
    - Calcule le solde restant à payer (70%)
    """
    try:
        quote = db.execute(
            text("SELECT * FROM quotes WHERE id = :id AND tenant_id = :t"),
            {"id": quote_id, "t": tenant_id}
        ).mappings().first()

        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouvé ou accès non autorisé.")

        client_id = quote.get("client_id")
        if not client_id:
            find_client = db.execute(
                text("SELECT id FROM clients WHERE tenant_id = :t LIMIT 1"),
                {"t": tenant_id}
            ).mappings().first()
            client_id = find_client["id"] if find_client else str(uuid.uuid4())

        deposit_inv = db.execute(
            text("SELECT * FROM invoices WHERE quote_id = :qid AND tenant_id = :t AND (number LIKE 'FAC-AC30-%' OR invoice_number LIKE 'FAC-AC30-%') LIMIT 1"),
            {"qid": quote_id, "t": tenant_id}
        ).mappings().first()

        raw_items = quote.get("items") or []
        quote_items = json.loads(raw_items) if isinstance(raw_items, str) else list(raw_items)

        total_market_ht = float(quote.get("total_ht") or 0.0)
        total_market_tva = float(quote.get("total_tva") or 0.0)
        total_market_ttc = float(quote.get("total_ttc") or 0.0)

        final_items = list(quote_items)

        if deposit_inv:
            raw_dep_items = deposit_inv.get("items")
            dep_items_list = json.loads(raw_dep_items) if isinstance(raw_dep_items, str) else (list(raw_dep_items) if raw_dep_items else [])
            dep_num = deposit_inv.get("invoice_number") or deposit_inv.get("number") or "FAC-AC30"
            if dep_items_list:
                for dit in dep_items_list:
                    d_ht = float(dit.get("total_ht") or dit.get("unit_price_ht") or 0.0)
                    d_rate = float(dit.get("vat_rate") or 10.0)
                    d_title = dit.get("title", "Acompte")
                    final_items.append({
                        "reference": f"DED-{dit.get('reference', 'AC30')}",
                        "title": f"Déduction : {d_title} ({dep_num})",
                        "description": f"Déduction acompte 30% perçu",
                        "quantity": 1,
                        "unit": "forfait",
                        "unit_price_ht": -d_ht,
                        "vat_rate": d_rate,
                        "total_ht": -d_ht
                    })
            else:
                dep_ht = float(deposit_inv.get("total_ht") or 0.0)
                final_items.append({
                    "reference": "DED-ACOMPTE",
                    "title": f"Déduction acompte 30% perçu ({dep_num})",
                    "description": "Acompte réglé à la commande",
                    "quantity": 1,
                    "unit": "forfait",
                    "unit_price_ht": -dep_ht,
                    "vat_rate": 10.0,
                    "total_ht": -dep_ht
                })
            final_ht = round(total_market_ht - float(deposit_inv.get("total_ht") or 0.0), 2)
            final_tva = round(total_market_tva - float(deposit_inv.get("total_tva") or 0.0), 2)
            final_ttc = round(final_ht + final_tva, 2)
        else:
            final_ht = total_market_ht
            final_tva = total_market_tva
            final_ttc = total_market_ttc

        cnt_inv = db.execute(
            text("SELECT COUNT(*) as count FROM invoices WHERE tenant_id = :t"),
            {"t": tenant_id}
        ).mappings().first()
        inv_idx = (cnt_inv["count"] if cnt_inv else 0) + 1
        year = datetime.now().year
        final_inv_num = f"FAC-{year}-{inv_idx:04d}"
        new_inv_id = str(uuid.uuid4())

        db.execute(text("""
            INSERT INTO invoices (
                id, tenant_id, client_id, quote_id, invoice_number, number,
                client_name, total_ht, total_tva, total_ttc,
                amount_ht_cents, vat_amount_cents, amount_ttc_cents, amount_due_cents,
                status, is_paid, is_overdue, items, issue_date, due_date
            )
            VALUES (
                :id, :tid, :cid, :qid, :num, :num,
                :cname, :ht, :tva, :ttc,
                :ht_c, :tva_c, :ttc_c, :ttc_c,
                'issued', false, false, :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days'
            )
        """), {
            "id": new_inv_id,
            "tid": tenant_id,
            "cid": str(client_id),
            "qid": quote_id,
            "num": final_inv_num,
            "cname": quote.get("client_name") or "Client Particulier",
            "ht": final_ht,
            "tva": final_tva,
            "ttc": final_ttc,
            "ht_c": int(round(final_ht * 100)),
            "tva_c": int(round(final_tva * 100)),
            "ttc_c": int(round(final_ttc * 100)),
            "items": json.dumps(final_items)
        })

        db.execute(
            text("UPDATE quotes SET status = 'invoiced' WHERE id = :id AND tenant_id = :t"),
            {"id": quote_id, "t": tenant_id}
        )
        db.commit()

        return {
            "status": "success",
            "message": f"Facture de solde {final_inv_num} générée avec déduction d'acompte.",
            "invoice_id": new_inv_id,
            "invoice_number": final_inv_num,
            "total_ht": final_ht,
            "total_ttc": final_ttc,
            "deposit_deducted": float(deposit_inv.get("total_ttc") or 0.0) if deposit_inv else 0.0
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        import logging
        logging.getLogger("artisanflow.quotes").error(f"Error creating final invoice: {e}")
        raise HTTPException(status_code=500, detail="Une erreur interne est survenue lors de la création de la facture.")


@router.post("/{invoice_id}/pay")
def mark_invoice_as_paid(
    invoice_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Marque une facture comme payée (accès strictement restreint au tenant propriétaire)."""
    row = db.execute(
        text("SELECT id, invoice_number, number FROM invoices WHERE id = :id AND tenant_id = :t"),
        {"id": invoice_id, "t": tenant_id}
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Facture introuvable ou accès non autorisé.")

    db.execute(
        text("UPDATE invoices SET status = 'paid', is_paid = true, amount_due_cents = 0 WHERE id = :id AND tenant_id = :t"),
        {"id": invoice_id, "t": tenant_id}
    )
    db.commit()

    return {"status": "success", "message": f"Facture {row.get('invoice_number') or row.get('number')} marquée comme payée avec succès."}


@router.get("/{invoice_id}/pdf")
def get_invoice_pdf(
    invoice_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Télécharge le PDF légal de la facture (sécurisé multi-tenant)."""
    row = db.execute(
        text("SELECT * FROM invoices WHERE id = :id AND tenant_id = :t"),
        {"id": invoice_id, "t": tenant_id}
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Facture introuvable ou accès non autorisé.")

    comp_row = db.execute(
        text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first()
    company = dict(comp_row) if comp_row else {}

    client_row = None
    if row.get("client_id"):
        client_row = db.execute(
            text("SELECT * FROM clients WHERE id = :cid AND tenant_id = :t LIMIT 1"),
            {"cid": row.get("client_id"), "t": tenant_id}
        ).mappings().first()

    raw_items = row.get("items")
    items = json.loads(raw_items) if isinstance(raw_items, str) else (list(raw_items) if raw_items else [])

    tot_ht = float(row.get("total_ht") or (row.get("amount_ht_cents", 0) / 100) or 0.0)
    tot_tva = float(row.get("total_tva") or (row.get("vat_amount_cents", 0) / 100) or 0.0)
    tot_ttc = float(row.get("total_ttc") or (row.get("amount_ttc_cents", 0) / 100) or (tot_ht + tot_tva))

    data = {
        "invoice_number": row.get("invoice_number") or row.get("number") or f"FAC-{invoice_id[:8].upper()}",
        "client_name": (client_row.get("name") if client_row else None) or row.get("client_name") or "Client Particulier",
        "client_address": (client_row.get("address") if client_row else None) or row.get("address") or "Adresse non renseignée",
        "client_phone": (client_row.get("phone") if client_row else None) or row.get("client_phone") or "",
        "issue_date": str(row.get("issue_date") or row.get("created_at") or ""),
        "due_date": str(row.get("due_date") or ""),
        "total_ht": tot_ht,
        "total_tva": tot_tva,
        "total_ttc": tot_ttc,
        "items": items,
        "is_invoice": True
    }

    gen = PDFGenerator()
    pdf_bytes = gen.generate_invoice_pdf(data, company, dict(client_row) if client_row else {})
    num = data["invoice_number"].replace('/', '_')

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename=Facture_{num}.pdf"}
    )


@router.get("/{invoice_id}/facturx-xml")
def get_invoice_facturx_xml(
    invoice_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Télécharge le fichier XML Factur-X officiel (Norme EN 16931 / UN/CEFACT CII - Réforme 2027)."""
    row = db.execute(
        text("SELECT * FROM invoices WHERE id = :id AND tenant_id = :t"),
        {"id": invoice_id, "t": tenant_id}
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Facture introuvable ou accès non autorisé.")

    comp_row = db.execute(
        text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first()
    company = dict(comp_row) if comp_row else {}

    client_row = None
    if row.get("client_id"):
        client_row = db.execute(
            text("SELECT * FROM clients WHERE id = :cid AND tenant_id = :t LIMIT 1"),
            {"cid": row.get("client_id"), "t": tenant_id}
        ).mappings().first()

    inv_dict = dict(row)
    inv_num = inv_dict.get("invoice_number") or inv_dict.get("number") or f"FAC-{invoice_id[:8]}"
    xml_bytes = generate_facturx_xml(inv_dict, company, dict(client_row) if client_row else {})

    return Response(
        content=xml_bytes,
        media_type="application/xml; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="FacturX_{inv_num}.xml"'}
    )


@router.get("/{invoice_id}/cerfa-tva-pdf")
@router.get("/{invoice_id}/cerfa-pdf")
def get_invoice_cerfa_pdf(
    invoice_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Télécharge l'attestation Cerfa TVA simplifiée BTP n° 13948*05 (sécurisé multi-tenant)."""
    row = db.execute(
        text("SELECT * FROM invoices WHERE id = :id AND tenant_id = :t"),
        {"id": invoice_id, "t": tenant_id}
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Facture introuvable ou accès non autorisé.")

    client_row = None
    if row.get("client_id"):
        client_row = db.execute(
            text("SELECT * FROM clients WHERE id = :cid AND tenant_id = :t LIMIT 1"),
            {"cid": row.get("client_id"), "t": tenant_id}
        ).mappings().first()

    comp_row = db.execute(
        text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first()
    company = dict(comp_row) if comp_row else {}

    tot_ttc = float(row.get("total_ttc") or (row.get("amount_ttc_cents", 0) / 100) or 0.0)

    data = {
        "invoice_number": row.get("invoice_number") or row.get("number") or f"FAC-{invoice_id[:8].upper()}",
        "client_name": (client_row.get("name") if client_row else None) or row.get("client_name") or "Client Particulier",
        "client_address": (client_row.get("address") if client_row else None) or row.get("address") or "Adresse non renseignée",
        "created_at": str(row.get("issue_date") or row.get("created_at") or ""),
        "total_ttc": tot_ttc
    }

    gen = PDFGenerator()
    pdf_bytes = gen.generate_cerfa_vat_pdf(data, company, dict(client_row) if client_row else {})
    num = data["invoice_number"].replace('/', '_')

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename=Cerfa_TVA_{num}.pdf"}
    )
