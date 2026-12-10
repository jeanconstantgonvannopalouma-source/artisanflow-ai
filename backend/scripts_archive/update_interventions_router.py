import os

interventions_py_path = os.path.join("app", "routers", "interventions.py")

code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from datetime import datetime, date
import uuid
import json

from app.database import get_db

router = APIRouter(prefix="/api/v1/interventions", tags=["Interventions"])

class InterventionCreate(BaseModel):
    client_name: str
    client_phone: Optional[str] = None
    address: Optional[str] = None
    title: str
    intervention_type: Optional[str] = "Dépannage"
    scheduled_date: Optional[str] = None
    scheduled_time: Optional[str] = "09:00"
    notes: Optional[str] = None
    quote_id: Optional[str] = None

class InterventionSign(BaseModel):
    signature_data: str # Base64 Data URL
    signer_name: str

class InterventionPhotoUpload(BaseModel):
    photo_type: str # 'before' or 'after'
    photo_url: str # Base64 or URL
    caption: Optional[str] = None

@router.get("/")
def list_interventions(
    tenant_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    query = """
        SELECT i.*, q.quote_number, q.amount_ttc_cents, q.total_ttc
        FROM interventions i
        LEFT JOIN quotes q ON i.quote_id = q.id
        WHERE i.tenant_id = :tenant_id
    """
    params = {"tenant_id": active_tenant}
    if status and status != "all":
        query += " AND i.status = :status"
        params["status"] = status
    query += " ORDER BY i.scheduled_date DESC, i.created_at DESC"

    rows = db.execute(text(query), params).mappings().all()
    results = []
    for r in rows:
        results.append({
            "id": str(r["id"]),
            "tenant_id": str(r["tenant_id"]),
            "client_name": r["client_name"],
            "client_phone": r["client_phone"] or "",
            "address": r["address"] or "",
            "title": r["title"],
            "intervention_type": r["intervention_type"] or "Dépannage",
            "scheduled_date": str(r["scheduled_date"]) if r["scheduled_date"] else None,
            "scheduled_time": r["scheduled_time"] or "09:00",
            "status": r["status"] or "scheduled",
            "notes": r["notes"] or "",
            "quote_id": str(r["quote_id"]) if r["quote_id"] else None,
            "invoice_id": str(r["invoice_id"]) if r["invoice_id"] else None,
            "quote_number": r["quote_number"] or None,
            "total_ttc": float(r["total_ttc"]) if r["total_ttc"] else (float(r["amount_ttc_cents"])/100.0 if r["amount_ttc_cents"] else None),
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
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    new_id = str(uuid.uuid4())
    sched_date = data.scheduled_date or str(date.today())
    
    # Trouver ou associer client si possible
    client_res = db.execute(
        text("SELECT id FROM clients WHERE tenant_id = :t AND name ILIKE :n LIMIT 1"),
        {"t": active_tenant, "n": f"%{data.client_name}%"}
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
        "tenant_id": active_tenant,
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

@router.post("/{intervention_id}/photos")
def add_photo(
    intervention_id: str,
    payload: InterventionPhotoUpload,
    db: Session = Depends(get_db)
):
    inter = db.execute(
        text("SELECT before_photos, after_photos FROM interventions WHERE id = :id"),
        {"id": intervention_id}
    ).mappings().first()
    
    if not inter:
        raise HTTPException(status_code=404, detail="Intervention introuvable")
        
    photo_entry = {
        "id": str(uuid.uuid4())[:8],
        "url": payload.photo_url,
        "caption": payload.caption or ("Photo Avant Travaux" if payload.photo_type == "before" else "Photo Après Réalisation"),
        "timestamp": datetime.now().strftime("%d/%m/%Y %H:%M")
    }
    
    col_name = "before_photos" if payload.photo_type == "before" else "after_photos"
    current_photos = inter[col_name] or []
    if isinstance(current_photos, str):
        current_photos = json.loads(current_photos)
    current_photos.append(photo_entry)
    
    db.execute(
        text(f"UPDATE interventions SET {col_name} = :p_data WHERE id = :id"),
        {"p_data": json.dumps(current_photos), "id": intervention_id}
    )
    db.commit()
    return {"status": "success", "photo": photo_entry}

@router.post("/{intervention_id}/sign")
def sign_intervention(
    intervention_id: str,
    payload: InterventionSign,
    db: Session = Depends(get_db)
):
    now = datetime.now()
    db.execute(text("""
        UPDATE interventions
        SET signature_data = :sig,
            signer_name = :signer,
            signed_at = :signed_at,
            completed_at = :signed_at,
            status = 'completed'
        WHERE id = :id
    """), {
        "id": intervention_id,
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

@router.post("/{intervention_id}/convert-to-final-invoice")
def convert_to_final_invoice(
    intervention_id: str,
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    inter = db.execute(
        text("SELECT * FROM interventions WHERE id = :id"),
        {"id": intervention_id}
    ).mappings().first()
    
    if not inter:
        raise HTTPException(status_code=404, detail="Intervention introuvable")
        
    quote = None
    if inter["quote_id"]:
        quote = db.execute(
            text("SELECT * FROM quotes WHERE id = :qid"),
            {"qid": inter["quote_id"]}
        ).mappings().first()

    # Calcul montants
    total_ht = float(quote["total_ht"]) if (quote and quote["total_ht"]) else 450.0
    total_tva = float(quote["total_tva"]) if (quote and quote["total_tva"]) else (total_ht * 0.10)
    total_ttc = float(quote["total_ttc"]) if (quote and quote["total_ttc"]) else (total_ht + total_tva)

    invoice_id = str(uuid.uuid4())
    year = datetime.now().year
    count = db.execute(text("SELECT count(*) FROM invoices WHERE tenant_id = :t"), {"t": active_tenant}).scalar() or 0
    invoice_number = f"FAC-{year}-{count + 1:04d}"

    db.execute(text("""
        INSERT INTO invoices (
            id, tenant_id, client_id, invoice_number, quote_id,
            status, issue_date, due_date,
            total_ht, total_tva, total_ttc,
            amount_ht_cents, vat_amount_cents, amount_ttc_cents,
            notes
        ) VALUES (
            :id, :tenant_id, :client_id, :num, :quote_id,
            'issued', CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days',
            :ht, :tva, :ttc,
            :ht_c, :tva_c, :ttc_c,
            :notes
        )
    """), {
        "id": invoice_id,
        "tenant_id": active_tenant,
        "client_id": inter["client_id"],
        "num": invoice_number,
        "quote_id": inter["quote_id"],
        "ht": total_ht,
        "tva": total_tva,
        "ttc": total_ttc,
        "ht_c": int(round(total_ht * 100)),
        "tva_c": int(round(total_tva * 100)),
        "ttc_c": int(round(total_ttc * 100)),
        "notes": f"Facture de solde relative a l'intervention du {inter['scheduled_date']} - {inter['title']}"
    })

    # Lier l'intervention à la facture
    db.execute(
        text("UPDATE interventions SET invoice_id = :inv_id WHERE id = :id"),
        {"inv_id": invoice_id, "id": intervention_id}
    )
    db.commit()

    return {
        "invoice_id": invoice_id,
        "invoice_number": invoice_number,
        "total_ttc": total_ttc,
        "message": f"Facture de solde {invoice_number} generee avec succes !"
    }
'''

with open(interventions_py_path, "w", encoding="utf-8") as f:
    f.write(code)

print("Router interventions.py mis a jour avec succes !")
