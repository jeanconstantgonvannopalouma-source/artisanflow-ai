import os

file_path = os.path.join("app", "routers", "quotes.py")

content = """
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional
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
    # Récupérer le devis
    quote = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).mappings().first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis non trouvé")
    
    # Créer la facture
    inv_sql = text('''
        INSERT INTO invoices (tenant_id, client_id, client_name, total_ht, total_tva, total_ttc, status, number)
        VALUES (:tid, :cid, :cn, :tht, :ttva, :tttc, 'pending', :num)
        RETURNING id
    ''')
    inv_res = db.execute(inv_sql, {
        "tid": quote["tenant_id"],
        "cid": quote["client_id"],
        "cn": quote["client_name"],
        "tht": quote["total_ht"],
        "ttva": quote["total_tva"],
        "tttc": quote["total_ttc"],
        "num": f"FAC-{quote['quote_number']}"
    }).fetchone()
    
    # Marquer le devis comme accepté
    db.execute(text("UPDATE quotes SET status = 'accepted' WHERE id = :id"), {"id": quote_id})
    db.commit()
    return {"status": "success", "invoice_id": str(inv_res[0])}

@router.post("/{quote_id}/sign")
def sign_quote(quote_id: str, db: Session = Depends(get_db)):
    sql = text("UPDATE quotes SET status = 'accepted' WHERE id = :id RETURNING id")
    res = db.execute(sql, {"id": quote_id}).fetchone()
    db.commit()
    if not res:
        raise HTTPException(status_code=404, detail="Devis non trouvé")
    return {"status": "success"}

@router.get("/{quote_id}/pdf")
def get_quote_pdf(quote_id: str, db: Session = Depends(get_db)):
    quote = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).mappings().first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis non trouvé")
    
    pdf_gen = PDFGenerator()
    # On simule les items pour le PDF
    items = [{"description": "Travaux de plomberie selon devis", "quantity": 1, "unit_price_ht": float(quote['total_ht']), "total_ht": float(quote['total_ht'])}]
    
    pdf_bytes = pdf_gen.generate_invoice_pdf(
        invoice_data=dict(quote),
        items=items,
        is_quote=True
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Devis_{quote['quote_number']}.pdf"}
    )
"""

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content.strip())
print(f"SUCCES : {file_path} a été réécrit proprement.")
