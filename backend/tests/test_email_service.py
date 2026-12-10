from app.database import SessionLocal
from sqlalchemy import text
from app.routers.emails import send_quote_email, send_deposit_receipt_email, send_closing_pack_email

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

def test_emails_pipeline():
    db = SessionLocal()
    try:
        print("\n" + "="*65)
        print("📧 TEST PIPELINE EMAILS BTP (DEVIS + ACOMPTE + PACK CLÔTURE)")
        print("="*65)

        # 1. Test envoi Devis
        q = db.execute(text("SELECT id, quote_number FROM quotes WHERE tenant_id = :t ORDER BY created_at DESC LIMIT 1"), {"t": TENANT_ID}).mappings().first()
        assert q is not None, "Aucun devis trouvé"
        print(f"[1/3] 📨 Test envoi devis #{q['quote_number']}...")
        res_q = send_quote_email(str(q["id"]), db)
        assert res_q["success"] is True
        print(f"      OK -> Destinataire: {res_q['recipient']} | Pièce: {res_q.get('attachments')}")

        # 2. Test envoi Reçu Acompte
        inv = db.execute(text("SELECT id, invoice_number FROM invoices WHERE tenant_id = :t ORDER BY created_at DESC LIMIT 1"), {"t": TENANT_ID}).mappings().first()
        assert inv is not None, "Aucune facture trouvée"
        print(f"[2/3] 💳 Test envoi reçu acompte #{inv['invoice_number']}...")
        res_inv = send_deposit_receipt_email(str(inv["id"]), db)
        assert res_inv["success"] is True
        print(f"      OK -> Destinataire: {res_inv['recipient']} | Pièce: {res_inv.get('attachments')}")

        # 3. Test envoi Pack Clôture (Solde + PV + CERFA)
        print(f"[3/3] 📦 Test envoi Pack Clôture (3 PDF) pour devis #{q['quote_number']}...")
        res_closing = send_closing_pack_email(str(q["id"]), db)
        assert res_closing["success"] is True
        print(f"      OK -> Destinataire: {res_closing['recipient']} | 3 Pièces: {res_closing.get('attachments')}")

        print("\n🎉 TOUS LES FLUX D'EMAILS BTP SONT 100% OPÉRATIONNELS !\n")
    finally:
        db.close()

if __name__ == "__main__":
    test_emails_pipeline()
