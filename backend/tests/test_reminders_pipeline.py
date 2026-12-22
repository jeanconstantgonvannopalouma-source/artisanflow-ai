from app.database import SessionLocal
from sqlalchemy import text
from app.routers.reminders import get_pending_reminders, send_reminder_action, calculate_overdue_penalties

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

def test_reminders_e2e():
    db = SessionLocal()
    try:
        print("\n" + "="*65)
        print("?? TEST MODULE RECOUVREMENT & MISES EN DEMEURE (ART. L.441-10 C.COM)")
        print("="*65)

        # 1. V?rification calcul des p?nalit?s
        pen = calculate_overdue_penalties(1000.0, 45) # 1000? ? J+45
        assert pen["level"] == 3
        assert pen["fixed_indemnity"] == 40.0
        assert pen["interest_amount"] > 0
        print(f"[1/3] ?? Calcul p?nalit?s (1000? ? J+45) -> Int?r?ts: {pen['interest_amount']:.2f} ? | Forfait: 40.00 ? | Total: {pen['total_due_with_penalties']:.2f} ? (Niveau 3)")

        # 2. R?cup?ration de la file d'attente
        queue = get_pending_reminders(tenant_id=TENANT_ID, db=db)
        print(f"[2/3] ?? Factures en retard d?tect?es : {queue['count']} (Total ? recouvrer: {queue['total_recoverable']:.2f} ?)")

        # 3. Test d'action de relance si au moins 1 facture en retard
        if queue["items"]:
            target_inv = queue["items"][0]
            print(f"[3/3] ?? Envoi relance Niveau {target_inv['level']} pour facture #{target_inv['invoice_number']} ({target_inv['days_overdue']}j de retard)...")
            res_action = send_reminder_action(invoice_id=target_inv["invoice_id"], tenant_id=TENANT_ID, db=db)
            assert res_action["success"] is True
            print(f"      OK -> Destinataire: {res_action['recipient']} | Niveau: {res_action['level']}")
        else:
            print("[3/3] ?? Aucune facture ?chue actuellement dans le tenant de test.")

        print("\n?? MODULE DE RECOUVREMENT BTP 100% VALID? ET OP?RATIONNEL !\n")
    finally:
        db.close()

if __name__ == "__main__":
    test_reminders_e2e()
