import os
from sqlalchemy import text
from app.database import engine

print("1. Assouplissement des contraintes de la table invoices dans Supabase...")
try:
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text("ALTER TABLE invoices ALTER COLUMN amount_ht_cents DROP NOT NULL;"))
        conn.execute(text("ALTER TABLE invoices ALTER COLUMN amount_ttc_cents DROP NOT NULL;"))
        conn.execute(text("ALTER TABLE invoices ALTER COLUMN vat_amount_cents DROP NOT NULL;"))
        conn.execute(text("ALTER TABLE invoices ALTER COLUMN amount_due_cents DROP NOT NULL;"))
        conn.execute(text("ALTER TABLE invoices ALTER COLUMN amount_paid_cents DROP NOT NULL;"))
    print("OK: Contraintes assouplies avec succes.")
except Exception as e:
    print(f"Info migration DB: {e}")

# 2. Mise a jour securisee de app/routers/quotes.py
quotes_path = os.path.join("app", "routers", "quotes.py")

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
        total_ttc = float(q_dict.get("total_ttc") or round(total_ht * 1.20, 2))
        total_tva = float(q_dict.get("total_tva") or round(total_ttc - total_ht, 2))
        
        ht_cents = int(round(total_ht * 100))
        ttc_cents = int(round(total_ttc * 100))
        vat_cents = int(round(total_tva * 100))
        
        # Generer un numero propre sans prefixe double
        raw_num = str(q_dict.get("quote_number") or datetime.now().strftime("%Y%m%d%H%M"))
        clean_num = raw_num.replace("FAC-", "").replace("DEV-", "")
        inv_num = f"FAC-{clean_num}"
        
        now = datetime.now()
        due_date = now + timedelta(days=30)
        
        # 2. Inserer avec tous les champs requis
        inv_sql = text('''
            INSERT INTO invoices (
                tenant_id, client_id, client_name, number, invoice_number,
                total_ht, total_tva, total_ttc,
                amount_ht_cents, amount_ttc_cents, vat_amount_cents,
                amount_due_cents, amount_paid_cents, vat_rate,
                status, issue_date, due_date
            )
            VALUES (
                :tid, :cid, :cn, :num, :num,
                :tht, :ttva, :tttc,
                :ht_cents, :ttc_cents, :vat_cents,
                :due_cents, 0, 20.0,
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
            "ht_cents": ht_cents,
            "ttc_cents": ttc_cents,
            "vat_cents": vat_cents,
            "due_cents": ttc_cents,
            "issue": now,
            "due": due_date
        }).fetchone()
        
        # 3. Marquer le devis comme accepte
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

with open(quotes_path, "w", encoding="utf-8") as f:
    f.write(content.strip())

print(f"OK: {quotes_path} mis a jour avec tous les montants en centimes.")
