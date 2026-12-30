"""
ArtisanFlow AI - Routeur Interventions & Fiches de Chantier
Gestion du planning terrain, téléversement de photos Avant/Après,
signature électronique du Procès-Verbal de Réception (PV),
génération du PV PDF et conversion immédiate en facture de solde avec déduction d'acompte 30%.
Sécurisé multi-tenant avec validation de jeton JWT Supabase.
"""
import uuid
import json
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.core.auth import get_current_tenant_id
from app.services.pdf_generator import PDFGenerator
from app.routers.settings import get_tenant_company_info

router = APIRouter(prefix="/interventions", tags=["Interventions"])


class InterventionCreate(BaseModel):
    client_name: str
    client_phone: Optional[str] = None
    address: Optional[str] = None
    title: str
    intervention_type: Optional[str] = "depannage"
    scheduled_date: Optional[str] = None
    scheduled_time: Optional[str] = "09:00"
    notes: Optional[str] = None
    quote_id: Optional[str] = None


class InterventionUpdate(BaseModel):
    title: Optional[str] = None
    intervention_type: Optional[str] = None
    scheduled_date: Optional[str] = None
    scheduled_time: Optional[str] = None
    client_name: Optional[str] = None
    client_phone: Optional[str] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class InterventionSign(BaseModel):
    signature_data: str  # Base64 Data URL
    signer_name: str


class InterventionPhotoUpload(BaseModel):
    photo_type: str  # 'before' or 'after'
    photo_url: str   # Base64 or URL
    caption: Optional[str] = None


@router.get("/")
def list_interventions(
    status_filter: Optional[str] = Query(None, alias="status"),
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Liste toutes les interventions appartenant strictement au tenant connecté."""
    query = """
        SELECT i.*, q.quote_number, q.amount_ttc_cents, q.total_ttc
        FROM interventions i
        LEFT JOIN quotes q ON i.quote_id = q.id
        WHERE i.tenant_id = :tenant_id
    """
    params = {"tenant_id": tenant_id}

    if status_filter and status_filter != "all":
        query += " AND i.status = :status"
        params["status"] = status_filter

    query += " ORDER BY i.scheduled_date ASC, i.scheduled_time ASC, i.created_at DESC"
    rows = db.execute(text(query), params).mappings().all()

    results = []
    for r in rows:
        results.append({
            "id": str(r["id"]),
            "tenant_id": str(r["tenant_id"]),
            "client_id": str(r["client_id"]) if r["client_id"] else None,
            "client_name": r["client_name"] or "Client Inconnu",
            "client_phone": r["client_phone"] or "",
            "address": r["address"] or "",
            "title": r["title"] or "Intervention Chantier",
            "intervention_type": r["intervention_type"] or "depannage",
            "scheduled_date": str(r["scheduled_date"]) if r["scheduled_date"] else None,
            "scheduled_time": r["scheduled_time"] or "09:00",
            "status": r["status"] or "scheduled",
            "notes": r["notes"] or "",
            "quote_id": str(r["quote_id"]) if r["quote_id"] else None,
            "invoice_id": str(r["invoice_id"]) if r["invoice_id"] else None,
            "quote_number": r["quote_number"] or None,
            "total_ttc": float(r["total_ttc"]) if r["total_ttc"] else (float(r["amount_ttc_cents"]) / 100.0 if r.get("amount_ttc_cents") else None),
            "before_photos": r["before_photos"] or [],
            "after_photos": r["after_photos"] or [],
            "signature_data": r["signature_data"],
            "signer_name": r["signer_name"],
            "signed_at": str(r["signed_at"]) if r["signed_at"] else None,
            "created_at": str(r["created_at"]) if r["created_at"] else None
        })
    return results


@router.post("/")
def create_intervention(
    data: InterventionCreate,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Crée une nouvelle intervention planifiée pour le tenant authentifié."""
    new_id = str(uuid.uuid4())
    sched_date = data.scheduled_date or str(date.today())

    # Trouver client correspondant dans l'espace de ce tenant
    client_res = db.execute(
        text("SELECT id FROM clients WHERE tenant_id = :t AND (name ILIKE :n OR company_name ILIKE :n) LIMIT 1"),
        {"t": tenant_id, "n": f"%{data.client_name}%"}
    ).mappings().first()
    client_id = str(client_res["id"]) if client_res else None

    insert_sql = """
        INSERT INTO interventions (
            id, tenant_id, client_id, client_name, client_phone, address,
            title, intervention_type, scheduled_date, scheduled_time, status, notes, quote_id
        ) VALUES (
            :id, :tenant_id, :client_id, :client_name, :client_phone, :address,
            :title, :intervention_type, :scheduled_date, :scheduled_time, 'scheduled', :notes, :quote_id
        )
    """
    db.execute(text(insert_sql), {
        "id": new_id,
        "tenant_id": tenant_id,
        "client_id": client_id,
        "client_name": data.client_name,
        "client_phone": data.client_phone,
        "address": data.address,
        "title": data.title,
        "intervention_type": data.intervention_type,
        "scheduled_date": sched_date,
        "scheduled_time": data.scheduled_time,
        "notes": data.notes,
        "quote_id": data.quote_id
    })
    db.commit()

    return {"id": new_id, "status": "scheduled", "message": "Intervention planifiée avec succès"}


@router.patch("/{intervention_id}/status")
def update_status(
    intervention_id: str,
    status_val: str = Query(..., alias="status"),
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Met à jour le statut de l'intervention (contrôle strict de tenant)."""
    inter = db.execute(
        text("SELECT id FROM interventions WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": intervention_id, "tenant_id": tenant_id}
    ).first()

    if not inter:
        raise HTTPException(status_code=404, detail="Intervention introuvable ou accès non autorisé.")

    completed_at = datetime.utcnow() if status_val == "completed" else None
    db.execute(
        text("UPDATE interventions SET status = :st, completed_at = :cat WHERE id = :id AND tenant_id = :tenant_id"),
        {"st": status_val, "cat": completed_at, "id": intervention_id, "tenant_id": tenant_id}
    )
    db.commit()

    return {"status": "success", "new_status": status_val}


@router.put("/{intervention_id}")
def update_intervention(
    intervention_id: str,
    payload: InterventionUpdate,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Met à jour une intervention existante."""
    inter = db.execute(
        text("SELECT id FROM interventions WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": intervention_id, "tenant_id": tenant_id}
    ).first()

    if not inter:
        raise HTTPException(status_code=404, detail="Intervention introuvable ou accès non autorisé.")

    fields = []
    params = {"id": intervention_id, "tenant_id": tenant_id}

    if payload.title is not None:
        fields.append("title = :title")
        params["title"] = payload.title
    if payload.intervention_type is not None:
        fields.append("intervention_type = :itype")
        params["itype"] = payload.intervention_type
    if payload.scheduled_date is not None:
        fields.append("scheduled_date = :sdate")
        params["sdate"] = payload.scheduled_date
    if payload.scheduled_time is not None:
        fields.append("scheduled_time = :stime")
        params["stime"] = payload.scheduled_time
    if payload.client_name is not None:
        fields.append("client_name = :cname")
        params["cname"] = payload.client_name
    if payload.client_phone is not None:
        fields.append("client_phone = :cphone")
        params["cphone"] = payload.client_phone
    if payload.address is not None:
        fields.append("address = :addr")
        params["addr"] = payload.address
    if payload.notes is not None:
        fields.append("notes = :notes")
        params["notes"] = payload.notes
    if payload.status is not None:
        fields.append("status = :status")
        params["status"] = payload.status

    if fields:
        sql = f"UPDATE interventions SET {', '.join(fields)} WHERE id = :id AND tenant_id = :tenant_id"
        db.execute(text(sql), params)
        db.commit()

    return {"status": "success"}


@router.delete("/{intervention_id}")
def delete_intervention(
    intervention_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Supprime une intervention (accès réservé au propriétaire)."""
    result = db.execute(
        text("DELETE FROM interventions WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": intervention_id, "tenant_id": tenant_id}
    )
    db.commit()

    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Intervention introuvable ou déjà supprimée.")

    return {"status": "success", "message": "Intervention supprimée avec succès."}


@router.post("/{intervention_id}/photos")
def add_photo(
    intervention_id: str,
    payload: InterventionPhotoUpload,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Ajoute une photo Avant ou Après travaux sur le chantier."""
    inter = db.execute(
        text("SELECT before_photos, after_photos FROM interventions WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": intervention_id, "tenant_id": tenant_id}
    ).mappings().first()

    if not inter:
        raise HTTPException(status_code=404, detail="Intervention introuvable ou accès non autorisé.")

    photo_entry = {
        "id": str(uuid.uuid4())[:8],
        "url": payload.photo_url,
        "caption": payload.caption or ("Photo Avant Travaux" if payload.photo_type == "before" else "Photo Après Réalisation"),
        "timestamp": datetime.now().strftime("%d/%m/%Y %H:%M")
    }

    col_name = "before_photos" if payload.photo_type == "before" else "after_photos"
    current_photos = inter[col_name] or []

    if isinstance(current_photos, str):
        try:
            current_photos = json.loads(current_photos)
        except Exception:
            current_photos = []

    current_photos.append(photo_entry)

    db.execute(
        text(f"UPDATE interventions SET {col_name} = :p_data WHERE id = :id AND tenant_id = :tenant_id"),
        {"p_data": json.dumps(current_photos), "id": intervention_id, "tenant_id": tenant_id}
    )
    db.commit()

    return {"status": "success", "photo": photo_entry}


@router.post("/{intervention_id}/sign")
def sign_intervention(
    intervention_id: str,
    payload: InterventionSign,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Enregistre la signature client sur le PV de réception de chantier."""
    inter = db.execute(
        text("SELECT id FROM interventions WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": intervention_id, "tenant_id": tenant_id}
    ).first()

    if not inter:
        raise HTTPException(status_code=404, detail="Intervention introuvable ou accès non autorisé.")

    now = datetime.now()
    db.execute(text("""
        UPDATE interventions
        SET signature_data = :sig,
            signer_name = :signer,
            signed_at = :signed_at,
            completed_at = :signed_at,
            status = 'completed'
        WHERE id = :id AND tenant_id = :tenant_id
    """), {
        "id": intervention_id,
        "tenant_id": tenant_id,
        "sig": payload.signature_data,
        "signer": payload.signer_name,
        "signed_at": now
    })
    db.commit()

    return {
        "status": "completed",
        "message": "PV de réception signé avec succès",
        "signed_at": now.strftime("%d/%m/%Y à %H:%M")
    }


@router.get("/{intervention_id}/pdf")
def get_intervention_pdf(
    intervention_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Télécharge le Procès-Verbal de réception de travaux en PDF."""
    inter = db.execute(
        text("SELECT * FROM interventions WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": intervention_id, "tenant_id": tenant_id}
    ).mappings().first()

    if not inter:
        raise HTTPException(status_code=404, detail="Intervention introuvable ou accès non autorisé.")

    company = get_tenant_company_info(db, tenant_id)
    gen = PDFGenerator()
    pdf_bytes = gen.generate_intervention_pdf(dict(inter), company)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=PV_Intervention_{str(inter['id'])[:8]}.pdf"}
    )


@router.post("/{intervention_id}/convert-to-final-invoice")
def convert_to_final_invoice(
    intervention_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Convertit l'intervention terminée en facture de solde pour le tenant connecté avec déduction de l'acompte 30%."""
    inter = db.execute(
        text("SELECT * FROM interventions WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": intervention_id, "tenant_id": tenant_id}
    ).mappings().first()

    if not inter:
        raise HTTPException(status_code=404, detail="Intervention introuvable ou accès non autorisé.")

    quote = None
    quote_items = []
    deposit_inv = None

    if inter["quote_id"]:
        quote = db.execute(
            text("SELECT * FROM quotes WHERE id = :qid AND tenant_id = :tenant_id"),
            {"qid": inter["quote_id"], "tenant_id": tenant_id}
        ).mappings().first()

        if quote and quote["items"]:
            if isinstance(quote["items"], str):
                try:
                    quote_items = json.loads(quote["items"])
                except Exception:
                    quote_items = []
            else:
                quote_items = list(quote["items"])

        # Vérifier si un acompte 30% existe pour ce devis
        deposit_inv = db.execute(
            text("SELECT * FROM invoices WHERE quote_id = :qid AND tenant_id = :t AND (number LIKE 'FAC-AC30-%' OR invoice_number LIKE 'FAC-AC30-%') LIMIT 1"),
            {"qid": inter["quote_id"], "t": tenant_id}
        ).mappings().first()

    total_market_ht = float(quote["total_ht"]) if (quote and quote.get("total_ht")) else 280.0
    total_market_tva = float(quote["total_tva"]) if (quote and quote.get("total_tva")) else round(total_market_ht * 0.10, 2)
    total_market_ttc = float(quote["total_ttc"]) if (quote and quote.get("total_ttc")) else round(total_market_ht + total_market_tva, 2)

    final_items = list(quote_items) if quote_items else [{
        "reference": "INTERV",
        "title": inter["title"] or "Intervention Chantier",
        "description": inter["notes"] or "Prestation réalisée selon PV de réception",
        "quantity": 1,
        "unit": "forfait",
        "unit_price_ht": total_market_ht,
        "vat_rate": 10.0,
        "total_ht": total_market_ht
    }]

    if deposit_inv:
        dep_ht = float(deposit_inv.get("total_ht") or 0.0)
        dep_num = deposit_inv.get("invoice_number") or deposit_inv.get("number") or "FAC-AC30"
        final_items.append({
            "reference": "DED-ACOMPTE",
            "title": f"Déduction acompte 30% perçu ({dep_num})",
            "description": "Règlement acompte reçu à la commande",
            "quantity": 1,
            "unit": "forfait",
            "unit_price_ht": -dep_ht,
            "vat_rate": 10.0,
            "total_ht": -dep_ht
        })
        final_ht = round(total_market_ht - dep_ht, 2)
        final_tva = round(total_market_tva - float(deposit_inv.get("total_tva") or 0.0), 2)
        final_ttc = round(final_ht + final_tva, 2)
    else:
        final_ht = total_market_ht
        final_tva = total_market_tva
        final_ttc = total_market_ttc

    invoice_id = str(uuid.uuid4())
    year = datetime.now().year
    count = db.execute(text("SELECT count(*) FROM invoices WHERE tenant_id = :t"), {"t": tenant_id}).scalar() or 0
    invoice_number = f"FAC-{year}-{count + 1:04d}"

    db.execute(text("""
        INSERT INTO invoices (
            id, tenant_id, client_id, client_name, client_phone, address,
            invoice_number, number, quote_id,
            status, issue_date, due_date,
            total_ht, total_tva, total_ttc,
            amount_ht_cents, vat_amount_cents, amount_ttc_cents, amount_due_cents,
            is_paid, is_overdue, notes, items
        ) VALUES (
            :id, :tenant_id, :client_id, :client_name, :client_phone, :address,
            :num, :num, :quote_id,
            'sent', CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days',
            :ht, :tva, :ttc,
            :ht_c, :tva_c, :ttc_c, :ttc_c,
            false, false, :notes, :items
        )
    """), {
        "id": invoice_id,
        "tenant_id": tenant_id,
        "client_id": inter["client_id"],
        "client_name": inter["client_name"],
        "client_phone": inter["client_phone"],
        "address": inter["address"],
        "num": invoice_number,
        "quote_id": inter["quote_id"],
        "ht": final_ht,
        "tva": final_tva,
        "ttc": final_ttc,
        "ht_c": int(round(final_ht * 100)),
        "tva_c": int(round(final_tva * 100)),
        "ttc_c": int(round(final_ttc * 100)),
        "notes": f"Facture de solde d'intervention du {inter['scheduled_date']} - {inter['title']}",
        "items": json.dumps(final_items)
    })

    # Lier l'intervention à la facture et la marquer terminée
    db.execute(
        text("UPDATE interventions SET invoice_id = :inv_id, status = 'completed' WHERE id = :id AND tenant_id = :tenant_id"),
        {"inv_id": invoice_id, "id": intervention_id, "tenant_id": tenant_id}
    )

    if inter.get("quote_id"):
        db.execute(
            text("UPDATE quotes SET status = 'invoiced' WHERE id = :qid AND tenant_id = :t"),
            {"qid": inter["quote_id"], "t": tenant_id}
        )

    db.commit()

    return {
        "invoice_id": invoice_id,
        "invoice_number": invoice_number,
        "total_ttc": final_ttc,
        "message": f"Facture de solde {invoice_number} générée avec succès !"
    }
