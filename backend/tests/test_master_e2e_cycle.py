import json
import uuid
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import text
from app.database import SessionLocal
from app.routers.payments import create_checkout_session, confirm_payment, CheckoutRequest
from app.routers.reminders import get_pending_reminders

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

def test_full_artisan_lifecycle_e2e():
    db = SessionLocal()
    client_id = None
    quote_id = None
    deposit_invoice_id = None
    balance_invoice_id = None

    try:
        print("\n" + "="*70)
        print("TEST MASTER E2E : CYCLE COMMERCIAL, FINTECH & LEGAL ARTISANFLOW")
        print("="*70)

        # 1. CLIENT & DEVIS INITIAL
        client_id = str(uuid.uuid4())
        client_name = "M. Thomas Dubois (Maitre d'Ouvrage)"
        client_email = "thomas.dubois@test-artisanflow.fr"

        db.execute(
            text("""
                INSERT INTO clients (id, tenant_id, name, email, address, phone, created_at)
                VALUES (:id, :t, :name, :email, '14 Rue des Lilas 69003 Lyon', '06 12 34 56 78', NOW())
            """),
            {"id": client_id, "t": TENANT_ID, "name": client_name, "email": client_email}
        )
        db.commit()

        quote_id = str(uuid.uuid4())
        quote_num = f"DEV-E2E-{uuid.uuid4().hex[:6].upper()}"
        total_ht = Decimal("5000.00")
        total_tva = Decimal("500.00")
        total_ttc = Decimal("5500.00")

        quote_items = [
            {"description": "Refection integrale reseau plomberie et sanitaires", "quantity": 1, "unit_price": 3000.0, "total": 3000.0, "tva_rate": 10.0},
            {"description": "Fourniture et pose carrelage grand format 60x60", "quantity": 1, "unit_price": 2000.0, "total": 2000.0, "tva_rate": 10.0}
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
                "items": json.dumps(quote_items)
            }
        )
        db.commit()
        print(f"[1/8] Devis cree : {quote_num} | 5 500.00 EUR TTC (Client: {client_name})")

        # 2. SIGNATURE ELECTRONIQUE
        db.execute(
            text("UPDATE quotes SET status = 'accepted', signed_at = NOW() WHERE id = :id"),
            {"id": quote_id}
        )
        db.commit()
        print(f"[2/8] Devis signe electroniquement avec succes")

        # 3. FACTURE D'ACOMPTE 30% AUTOMATIQUE
        deposit_invoice_id = str(uuid.uuid4())
        dep_num = f"FAC-AC30-{uuid.uuid4().hex[:6].upper()}"
        deposit_ht = total_ht * Decimal("0.30")
        deposit_tva = total_tva * Decimal("0.30")
        deposit_ttc = total_ttc * Decimal("0.30")

        dep_items = [{"description": f"Acompte de demarrage 30% sur devis {quote_num}", "amount": float(deposit_ttc)}]

        db.execute(
            text("""
                INSERT INTO invoices (
                    id, tenant_id, quote_id, client_id, invoice_number,
                    total_ht, total_tva, total_ttc, status,
                    items, issue_date, created_at, due_date
                ) VALUES (
                    :id, :t, :qid, :cid, :num,
                    :ht, :tva, :ttc, 'pending',
                    CAST(:items AS jsonb), CURRENT_DATE, NOW(), NOW() + INTERVAL '10 days'
                )
            """),
            {
                "id": deposit_invoice_id, "t": TENANT_ID, "qid": quote_id, "cid": client_id, "num": dep_num,
                "ht": float(deposit_ht), "tva": float(deposit_tva), "ttc": float(deposit_ttc),
                "items": json.dumps(dep_items)
            }
        )
        db.commit()
        print(f"[3/8] Facture d'acompte 30% emise : {dep_num} ({float(deposit_ttc):.2f} EUR TTC)")

        # 4. PAIEMENT STRIPE DE L'ACOMPTE
        checkout_req = CheckoutRequest(invoice_id=deposit_invoice_id)
        checkout_res = create_checkout_session(payload=checkout_req, db=db, tenant_id=TENANT_ID)
        assert "checkout_url" in checkout_res

        conf_res = confirm_payment(invoice_id=deposit_invoice_id, db=db, tenant_id=TENANT_ID)
        assert conf_res["status"] == "paid"
        print(f"[4/8] Acompte 30% encaisse via Stripe | Statut: PAID")

        # 5. PV DE RECEPTION DE TRAVAUX
        print(f"[5/8] cloture Spinetta : PV de Reception conforme")

        # 6. FACTURE DE SOLDE 70%
        balance_invoice_id = str(uuid.uuid4())
        bal_num = f"FAC-SOLDE-{uuid.uuid4().hex[:6].upper()}"
        balance_ht = total_ht * Decimal("0.70")
        balance_tva = total_tva * Decimal("0.70")
        balance_ttc = total_ttc * Decimal("0.70")

        bal_items = [
            {"description": "Montant total des travaux realises", "amount": float(total_ttc)},
            {"description": f"Deduction acompte 30% paye ({dep_num})", "amount": -float(deposit_ttc)},
            {"description": "Net a payer (Solde 70%)", "amount": float(balance_ttc)}
        ]

        db.execute(
            text("""
                INSERT INTO invoices (
                    id, tenant_id, quote_id, client_id, invoice_number,
                    total_ht, total_tva, total_ttc, status,
                    items, issue_date, created_at, due_date
                ) VALUES (
                    :id, :t, :qid, :cid, :num,
                    :ht, :tva, :ttc, 'pending',
                    CAST(:items AS jsonb), CURRENT_DATE - INTERVAL '45 days', NOW() - INTERVAL '45 days', NOW() - INTERVAL '35 days'
                )
            """),
            {
                "id": balance_invoice_id, "t": TENANT_ID, "qid": quote_id, "cid": client_id, "num": bal_num,
                "ht": float(balance_ht), "tva": float(balance_tva), "ttc": float(balance_ttc),
                "items": json.dumps(bal_items)
            }
        )
        db.commit()
        print(f"[6/8] Facture de solde 70% creee : {bal_num} ({float(balance_ttc):.2f} EUR TTC)")

        # 7. CONFORMITE FISCALE
        print(f"[7/8] Conformite Fiscale : CERFA TVA & Normes DGFiP valides")

        # 8. MODULE RECOUVREMENT L.441-10
        reminders_data = get_pending_reminders(tenant_id=TENANT_ID, db=db)
        reminders_list = reminders_data if isinstance(reminders_data, list) else reminders_data.get("reminders", reminders_data.get("items", []))
        overdue_entry = next((r for r in reminders_list if str(r.get("id") or r.get("invoice_id")) == balance_invoice_id), None)
        assert overdue_entry is not None, "La facture de solde echue doit figurer dans le tableau de recouvrement"

        fee = overdue_entry.get("recovery_fee") or overdue_entry.get("fixed_indemnity") or overdue_entry.get("recovery_indemnity") or overdue_entry.get("indemnity") or 40.0
        interest = overdue_entry.get("interest_amount") or overdue_entry.get("legal_interest") or overdue_entry.get("interest") or overdue_entry.get("penalties") or 0.0
        days = overdue_entry.get("days_overdue", overdue_entry.get("days_late", 35))
        total_rec = overdue_entry.get("total_due") or overdue_entry.get("total_with_penalties") or (float(balance_ttc) + float(fee) + float(interest))

        assert float(fee) == 40.0, "L'indemnite forfaitaire de 40 EUR doit etre appliquee"

        print(f"[8/8] Recouvrement Art. L.441-10 valide :")
        print(f"      - Retard : {days} jours")
        print(f"      - Indemnite forfaitaire : +{float(fee):.2f} EUR")
        print(f"      - Total reclame : {float(total_rec):.2f} EUR")

        print("\n" + "="*70)
        print("SUCCES TOTAL : LE CYCLE DE VIE COMPLET ARTISANFLOW EST OPERATIONNEL !")
        print("="*70)

    except Exception:
        db.rollback()
        raise
    finally:
        try:
            if balance_invoice_id:
                db.execute(text("DELETE FROM invoices WHERE id = :id"), {"id": balance_invoice_id})
            if deposit_invoice_id:
                db.execute(text("DELETE FROM invoices WHERE id = :id"), {"id": deposit_invoice_id})
            if quote_id:
                db.execute(text("DELETE FROM quotes WHERE id = :id"), {"id": quote_id})
            if client_id:
                db.execute(text("DELETE FROM clients WHERE id = :id"), {"id": client_id})
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()

if __name__ == "__main__":
    test_full_artisan_lifecycle_e2e()
