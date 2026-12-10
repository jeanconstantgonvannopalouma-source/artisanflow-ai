import os
from sqlalchemy import text
from app.database import engine

print("Verification et correction de la conversion Devis -> Facture...")

# 1. Script de reecriture propre et blindee de quotes.py
file_path = os.path.join("app", "routers", "quotes.py")

content = """
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timedelta
import uuid
from app.database import get_db
from app.services.pdf_generator import PDFGenerator

router = APIRouter(prefix="/quotes", tags=["quotes"])

@router.get("/")
def get_quotes(tenant_id: str, db: Session = Depends(get_db)):
    sql = text("SELECT * FROM quotes WHERE tenant_id = :tid ORDER BY created_at DESC")
    res = db.execute(sql, {"tid": tenant_id}).mappings().all()
    return list(res)

@router.post("/{quote_id}/convert-to-invoice")
def convert_quote(quote_id: str, db: Session = Depends(get_db)):
    try:
        # 1. Recuperer le devis
        quote_sql = text("SELECT * FROM quotes WHERE id::text = :id")
        quote = db.execute(quote_sql, {"id": quote_id}).mappings().first()
        
        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouve")
        
        q_dict = dict(quote)
        total_ht = float(q_dict.get("total_ht") or 0.0)
        total_ttc = float(q_dict.get("total_ttc") or total_ht * 1.20)
        total_tva = float(q_dict.get("total_tva") or (total_ttc - total_ht))
        amount_cents = int(round(total_ttc * 100))
        
        # Generer un numero de facture propre
        q_num = q_dict.get("quote_number") or "DEV"
        inv_num = f"FAC-{q_num.replace('DEV-', '')}"
        
        now = datetime.now()
        due_date = now + timedelta(days=30) # Echeance legale 30 jours
        
        # 2. Creer la facture avec tous les champs requis
        inv_sql = text('''
            INSERT INTO invoices (
                tenant_id, client_id, client_name, number, invoice_number,
                total_ht, total_tva, total_ttc, amount_due_cents, amount_paid_cents,
                status, issue_date, due_date
            )
            VALUES (
                :tid, :cid, :cn, :num, :num,
                :tht, :ttva, :tttc, :due_cents, 0,
                'pending', :issue, :due
            )
            RETURNING id
        ''')
        
        inv_res = db.execute(inv_sql, {
            "tid": q_dict.get("tenant_id"),
            "cid": q_dict.get("client_id"),
            "cn": q_dict.get("client_name") or "Client",
            "num": inv_num,
            "tht": total_ht,
            "ttva": total_tva,
            "tttc": total_ttc,
            "due_cents": amount_cents,
            "issue": now,
            "due": due_date
        }).fetchone()
        
        # 3. Mettre a jour le statut du devis en 'accepted'
        db.execute(text("UPDATE quotes SET status = 'accepted' WHERE id::text = :id"), {"id": quote_id})
        db.commit()
        
        return {
            "status": "success",
            "message": "Devis converti en facture avec succes",
            "invoice_id": str(inv_res[0]),
            "invoice_number": inv_num
        }
    except Exception as e:
        db.rollback()
        print(f"Erreur convert_quote: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{quote_id}/sign")
def sign_quote(quote_id: str, db: Session = Depends(get_db)):
    sql = text("UPDATE quotes SET status = 'accepted' WHERE id::text = :id RETURNING id")
    res = db.execute(sql, {"id": quote_id}).fetchone()
    db.commit()
    if not res:
        raise HTTPException(status_code=404, detail="Devis non trouve")
    return {"status": "success", "quote_id": str(res[0])}

@router.get("/{quote_id}/pdf")
def get_quote_pdf(quote_id: str, db: Session = Depends(get_db)):
    quote = db.execute(text("SELECT * FROM quotes WHERE id::text = :id"), {"id": quote_id}).mappings().first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis non trouve")
    
    pdf_gen = PDFGenerator()
    items = [{
        "description": "Travaux de plomberie / sanitaires selon devis",
        "quantity": 1,
        "unit_price_ht": float(quote.get("total_ht") or 0),
        "total_ht": float(quote.get("total_ht") or 0)
    }]
    
    pdf_bytes = pdf_gen.generate_invoice_pdf(
        invoice_data=dict(quote),
        items=items,
        is_quote=True
    )
    num = quote.get("quote_number") or quote_id
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Devis_{num}.pdf"}
    )
"""

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content.strip())

print(f"SUCCES : {file_path} mis a jour avec conversion Devis -> Facture securisee.")
