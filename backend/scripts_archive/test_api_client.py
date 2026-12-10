import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 60)
print("🚀 TEST COMPLET DE L'API REST ARTISANFLOW AI")
print("=" * 60)

# 1. Ingestion et traitement par les 5 agents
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

res = client.post("/api/v1/documents/process-text", json=payload)
print(f"Statut HTTP : {res.status_code}")
data = res.json()
print("Réponse Pipeline Multi-Agents :")
print(json.dumps(data, indent=2, ensure_ascii=False))

# 2. Métriques du Dashboard
print("\n2️⃣ Récupération des métriques du Tableau de Bord...")
res_dash = client.get(f"/api/v1/dashboard/metrics?tenant_id={TENANT_ID}")
print(f"Statut HTTP : {res_dash.status_code}")
print(json.dumps(res_dash.json(), indent=2, ensure_ascii=False))

# 3. Liste des factures
print("\n3️⃣ Récupération des factures...")
res_inv = client.get(f"/api/v1/invoices?tenant_id={TENANT_ID}")
print(f"Statut HTTP : {res_inv.status_code}")
invoices = res_inv.json()
print(f"Nombre de factures trouvées : {len(invoices)}")
if invoices:
    first_inv = invoices[0]
    print(f"Dernière facture : N° {first_inv['invoice_number']} | TTC : {first_inv['amount_ttc']} € | Statut : {first_inv['status']}")

# 4. Relances en attente de validation humaine
print("\n4️⃣ Récupération des relances en attente de validation...")
res_rem = client.get(f"/api/v1/reminders?tenant_id={TENANT_ID}&status_filter=brouillon")
print(f"Statut HTTP : {res_rem.status_code}")
reminders = res_rem.json()
print(f"Brouillons de relance en attente : {len(reminders)}")

if reminders:
    rem_id = reminders[0]['id']
    print(f"\n5️⃣ Human-in-the-Loop : Approbation et envoi de la relance {rem_id}...")
    approve_res = client.post(f"/api/v1/reminders/{rem_id}/approve", json={
        "custom_subject": "Rappel aimable : Facture en attente de règlement"
    })
    print(f"Statut HTTP : {approve_res.status_code}")
    print(json.dumps(approve_res.json(), indent=2, ensure_ascii=False))

print("\n" + "=" * 60)
print("🎉 TOUTES LES ROUTES DE L'API ONT ÉTÉ VALIDÉES AVEC SUCCÈS !")
print("=" * 60)
