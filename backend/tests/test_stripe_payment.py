import json
import uuid
from sqlalchemy import text
from app.database import SessionLocal
from app.routers.payments import create_checkout_session, confirm_payment, CheckoutRequest

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

def test_stripe_payment_flow():
    db = SessionLocal()
    test_invoice_id = None
    try:
        print("\n" + "="*65)
        print("💳 TEST PAIEMENT STRIPE : FACTURE D'ACOMPTE 30%")
        print("="*65)

        # 1. Vérifier la présence d'un client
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
                    INSERT INTO clients (id, tenant_id, name, email, address, created_at)
                    VALUES (:id, :t, 'Client Test Stripe', 'test.stripe@artisanflow.fr', '10 Rue de la Paix 75002 Paris', NOW())
                """),
                {"id": client_id, "t": TENANT_ID}
            )
            db.commit()

        # 2. Créer une facture d'acompte de test dédiée (statut pending)
        test_invoice_id = str(uuid.uuid4())
        inv_num = f"FAC-TEST-{uuid.uuid4().hex[:6].upper()}"
        inv_items = [{"description": "Acompte 30% travaux", "amount": 120.00}]
        
        db.execute(
            text("""
                INSERT INTO invoices (
                    id, tenant_id, client_id, invoice_number, 
                    total_ht, total_tva, total_ttc, status, 
                    items, issue_date, created_at, due_date
                ) VALUES (
                    :id, :t, :cid, :num,
                    100.00, 20.00, 120.00, 'pending',
                    CAST(:items AS jsonb),
                    CURRENT_DATE, NOW(), NOW() + INTERVAL '15 days'
                )
            """),
            {
                "id": test_invoice_id, 
                "t": TENANT_ID, 
                "cid": client_id, 
                "num": inv_num,
                "items": json.dumps(inv_items)
            }
        )
        db.commit()
        print(f"[1/3] 📄 Facture test créée : {inv_num} (120.00 € TTC)")

        # 3. Génération de la session de paiement Checkout
        print("[2/3] 🔗 Génération de la session Stripe Checkout...")
        req = CheckoutRequest(
            invoice_id=test_invoice_id,
            success_url="http://localhost:3000/sign/success",
            cancel_url="http://localhost:3000"
        )
        session_res = create_checkout_session(req, tenant_id=TENANT_ID, db=db)
        
        assert "checkout_url" in session_res, "L'URL de checkout doit être renvoyée"
        assert "session_id" in session_res, "Le session_id doit être renvoyé"
        print(f"      ✅ Session Stripe initialisée : {session_res['session_id']}")
        print(f"      🔗 Checkout URL : {session_res['checkout_url'][:60]}...")

        # 4. Confirmation du paiement
        print("[3/3] 💰 Confirmation de l'encaissement...")
        conf_res = confirm_payment(invoice_id=test_invoice_id, db=db, tenant_id=TENANT_ID)
        assert conf_res["success"] is True
        assert conf_res["status"] == "paid"
        print(f"      ✅ Statut mis à jour : {conf_res['status']}")

        # 5. Vérification de la persistance en base
        verif = db.execute(
            text("SELECT status, payment_date FROM invoices WHERE id = :id"),
            {"id": test_invoice_id}
        ).mappings().first()
        
        assert verif["status"] == "paid"
        assert verif["payment_date"] is not None
        print(f"      ✅ Persistance validée en BDD (Date : {verif['payment_date']})")
        print("\n🎉 FLUX DE PAIEMENT STRIPE VALIDÉ AVEC SUCCÈS !")

    except Exception:
        db.rollback()
        raise
    finally:
        try:
            if test_invoice_id:
                db.execute(text("DELETE FROM invoices WHERE id = :id"), {"id": test_invoice_id})
                db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()

if __name__ == "__main__":
    test_stripe_payment_flow()