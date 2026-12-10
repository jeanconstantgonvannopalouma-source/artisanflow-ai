from app.database import engine
from sqlalchemy.orm import sessionmaker
from app.routers.documents import process_text_notes, TextInputSchema

SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

# Test avec une dictée vocale typique
test_dictation = "Devis pour Madame Martin au 24 rue Victor Hugo : remplacement chauffe-eau 200L avec groupe de sécurité et 4 heures de main d'oeuvre"

print("--- TEST DICTÉE VOCALE DE L'ARTISAN ---")
print(f"Texte dicté : '{test_dictation}'")

res = process_text_notes(
    data=TextInputSchema(raw_text=test_dictation),
    tenant_id="1f6bab05-2753-49da-a452-1c4ee6ea9a88",
    db=db
)

print(f"\n✅ Client détecté : {res.get('client_name')}")
print(f"✅ Adresse : {res.get('address')}")
print(f"✅ Total HT : {res.get('total_ht')} €")
print(f"✅ Total TTC : {res.get('total_ttc')} €")
print(f"✅ Marge brute estimée : {res.get('estimated_margin_euro')} € ({res.get('estimated_margin_rate')}%)")
print("\nLignes de devis générées :")
for it in res.get("items", []):
    print(f"  - {it['title']} : {it['quantity']} {it['unit']} x {it['unit_price_ht']} € = {it['line_total_ht']} € HT (TVA {it['vat_rate']}%)")

db.close()
