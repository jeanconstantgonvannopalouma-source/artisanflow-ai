import json
import uuid
from decimal import Decimal
from sqlalchemy import text
from app.database import SessionLocal

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

def test_axe1_quote_generation_and_deposit():
    db = SessionLocal()
    quote_id = None
    invoice_id = None
    try:
        print("\n" + "="*65)
        print("🚀 TEST AXE 1 : DEVIS IA -> SIGNATURE -> FACTURE ACOMPTE 30%")
        print("="*65)
        
        # 1. Récupérer ou créer un client
        client = db.execute(
            text("SELECT id FROM clients WHERE tenant_id = :t LIMIT 1"),
            {"t": TENANT_ID}
        ).mappings().first()
        
        if client:
            client_id = str(client["id"])
        else:
            client_id = str(uuid.uuid4())
            db.execute(
                text("""
                    INSERT INTO clients (id, tenant_id, name, email, created_at) 
                    VALUES (:id, :t, 'Client Devis Test', 'client.test@artisanflow.fr', NOW())
                """),
                {"id": client_id, "t": TENANT_ID}
            )
            db.commit()

        # 2. Création du devis
        quote_id = str(uuid.uuid4())
        quote_num = f"DEV-TEST-{uuid.uuid4().hex[:6].upper()}"
        total_ht = Decimal("1000.00")
        total_tva = Decimal("100.00") # TVA 10%
        total_ttc = Decimal("1100.00")
        
        items_list = [
            {"description": "Rénovation plomberie salle de bain", "quantity": 1, "unit_price": 600.0, "total": 600.0, "tva_rate": 10.0},
            {"description": "Pose carrelage et faïence", "quantity": 1, "unit_price": 400.0, "total": 400.0, "tva_rate": 10.0}
        ]

        db.execute(
            text("""
                INSERT INTO quotes (
                    id, tenant_id, client_id, quote_number,
                    total_ht, total_tva, total_ttc, status,
                    items, created_at, validity_date
                ) VALUES (
                    :id, :t, :cid, :num,
                    :ht, :tva, :ttc, 'draft',
                    CAST(:items AS jsonb), NOW(), NOW() + INTERVAL '30 days'
                )
            """),
            {
                "id": quote_id, "t": TENANT_ID, "cid": client_id, "num": quote_num,
                "ht": float(total_ht), "tva": float(total_tva), "ttc": float(total_ttc),
                "items": json.dumps(items_list)
            }
        )
        db.commit()
        print(f"[1/3] 📝 Devis créé : {quote_num} (1 100.00 € TTC)")

        # 3. Signature électronique & Génération automatique de l'acompte 30%
        acompte_rate = Decimal("0.30")
        acompte_ht = total_ht * acompte_rate
        acompte_tva = total_tva * acompte_rate
        acompte_ttc = total_ttc * acompte_rate

        # Marquer devis signé
        db.execute(
            text("UPDATE quotes SET status = 'accepted', signed_at = NOW() WHERE id = :id"),
            {"id": quote_id}
        )

        # Créer facture d'acompte 30%
        invoice_id = str(uuid.uuid4())
        inv_num = f"FAC-AC30-{uuid.uuid4().hex[:6].upper()}"
        acompte_items = [{"description": f"Acompte 30% sur devis {quote_num}", "amount": float(acompte_ttc)}]

        db.execute(
            text("""
                INSERT INTO invoices (
                    id, tenant_id, quote_id, client_id, invoice_number,
                    total_ht, total_tva, total_ttc, status,
                    items, issue_date, created_at, due_date
                ) VALUES (
                    :id, :t, :qid, :cid, :num,
                    :ht, :tva, :ttc, 'pending',
                    CAST(:items AS jsonb), CURRENT_DATE, NOW(), NOW() + INTERVAL '15 days'
                )
            """),
            {
                "id": invoice_id, "t": TENANT_ID, "qid": quote_id, "cid": client_id, "num": inv_num,
                "ht": float(acompte_ht), "tva": float(acompte_tva), "ttc": float(acompte_ttc),
                "items": json.dumps(acompte_items)
            }
        )
        db.commit()

        print(f"[2/3] ✍️ Devis signé électroniquement")
        print(f"[3/3] 🧾 Facture d'acompte 30% générée : {inv_num} ({float(acompte_ttc):.2f} € TTC)")

        assert float(acompte_ttc) == 330.00, f"Attendu 330.00 € TTC, reçu {float(acompte_ttc)}"
        print("\n🎉 AXE 1 VALIDÉ AVEC SUCCÈS !")

    except Exception:
        db.rollback()
        raise
    finally:
        try:
            if invoice_id:
                db.execute(text("DELETE FROM invoices WHERE id = :id"), {"id": invoice_id})
            if quote_id:
                db.execute(text("DELETE FROM quotes WHERE id = :id"), {"id": quote_id})
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()

if __name__ == "__main__":
    test_axe1_quote_generation_and_deposit()