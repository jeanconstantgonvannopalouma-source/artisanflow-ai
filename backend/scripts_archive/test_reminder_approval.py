from app.database import engine
from sqlalchemy.orm import sessionmaker
from app.routers.reminders import approve_reminder, list_reminders

SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

rems = list_reminders(tenant_id="1f6bab05-2753-49da-a452-1c4ee6ea9a88", db=db)
print(f"Nombre de relances disponibles : {len(rems)}")

if rems:
    first_id = rems[0]["id"]
    print(f"Test approbation relance pour ID {first_id}...")
    res = approve_reminder(reminder_id=first_id, tenant_id="1f6bab05-2753-49da-a452-1c4ee6ea9a88", db=db)
    print(f"✅ Résultat : {res['message']}")
    print(f"   Facture : {res['invoice_number']} | Montant : {res['amount_ttc']} € TTC")

db.close()
