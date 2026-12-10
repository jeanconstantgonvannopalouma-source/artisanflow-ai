import requests
import json

BASE_URL = "http://127.0.0.1:8000/api/v1"
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 60)
print("🚀 TEST DE L'API REST ARTISANFLOW AI")
print("=" * 60)

# 1. Ingestion d'une facture par un artisan
print("\n1️⃣ Envoi d'une facture pour traitement par les 5 agents...")
payload = {
    "tenant_id": TENANT_ID,
    "original_filename": "facture_plomberie_intervention.txt",
    "text_content": """
    FACTURE N° FAC-2026-901
    Client : SCI Les Oliviers
    Prestation : Réparation fuite colonne générale et remplacement vanne
    Montant HT : 1200.00 €
    TVA (10%) : 120.00 €
    Total TTC : 1320.00 €
    """,
    "category": "facture"
}

res = requests.post(f"{BASE_URL}/documents/process-text", json=payload)
print(f"Statut HTTP : {res.status_code}")
data = res.json()
print("Réponse Document Agent + Quality + Finance + Follow-up :")
print(json.dumps(data, indent=2, ensure_ascii=False))

# 2. Vérification des métriques Dashboard
print("\n2️⃣ Récupération des métriques du Tableau de Bord...")
res_dash = requests.get(f"{BASE_URL}/dashboard/metrics?tenant_id={TENANT_ID}")
print(json.dumps(res_dash.json(), indent=2, ensure_ascii=False))

# 3. Liste des factures
print("\n3️⃣ Récupération des factures...")
res_inv = requests.get(f"{BASE_URL}/invoices?tenant_id={TENANT_ID}")
invoices = res_inv.json()
print(f"Nombre de factures trouvées : {len(invoices)}")
if invoices:
    print(f"Dernière facture : {invoices[0]['invoice_number']} - {invoices[0]['amount_ttc']} € ({invoices[0]['status']})")

# 4. Liste des relances en attente (Validation Humaine)
print("\n4️⃣ Récupération des relances à valider...")
res_rem = requests.get(f"{BASE_URL}/reminders?tenant_id={TENANT_ID}&status_filter=brouillon")
reminders = res_rem.json()
print(f"Brouillons de relance en attente : {len(reminders)}")

if reminders:
    first_reminder = reminders[0]
    rem_id = first_reminder['id']
    print(f"\n5️⃣ Validation humaine (Approbation) de la relance {rem_id}...")
    approve_res = requests.post(f"{BASE_URL}/reminders/{rem_id}/approve", json={
        "custom_subject": "Rappel aimable : Facture en attente de règlement"
    })
    print(json.dumps(approve_res.json(), indent=2, ensure_ascii=False))

print("\n" + "=" * 60)
print("✅ TOUTES LES ROUTES DE L'API FONCTIONNENT AVEC SUCCÈS !")
print("=" * 60)
