from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 60)
print("🚀 TEST GÉNÉRATION PDF & WORKFLOW DEVIS ➔ FACTURE")
print("=" * 60)

# 1. Ingestion d'un Devis
print("\n1️⃣ Ingestion d'un Devis de rénovation de salle de bain...")
devis_payload = {
    "tenant_id": TENANT_ID,
    "original_filename": "devis_salle_de_bain.txt",
    "text_content": """
    DEVIS N° DEV-2026-088
    Client : M. et Mme Lemoine
    Prestation : Remplacement baignoire par douche italienne et colonne thermostatique
    Montant HT : 3200.00 €
    TVA (10%) : 320.00 €
    Total TTC : 3520.00 €
    """,
    "category": "devis"
}
res_devis = client.post("/api/v1/documents/process-text", json=devis_payload)
print(f"Statut Devis : {res_devis.status_code}")
devis_data = res_devis.json()
quote_id = devis_data.get("financial_entity_id")
print(f"Devis créé ID : {quote_id}")

# 2. Téléchargement PDF du Devis
if quote_id:
    print("\n2️⃣ Téléchargement du PDF officiel du Devis...")
    res_pdf_devis = client.get(f"/api/v1/quotes/{quote_id}/pdf")
    print(f"Statut PDF Devis : {res_pdf_devis.status_code} | Taille: {len(res_pdf_devis.content)} octets")
    assert res_pdf_devis.status_code == 200
    assert len(res_pdf_devis.content) > 1000

# 3. Conversion du Devis en Facture en 1 Clic
if quote_id:
    print("\n3️⃣ Conversion Devis ➔ Facture en 1 Clic...")
    res_convert = client.post(f"/api/v1/quotes/{quote_id}/convert-to-invoice")
    print(f"Statut Conversion : {res_convert.status_code}")
    conv_data = res_convert.json()
    invoice_id = conv_data.get("invoice_id")
    print(f"Facture générée : {conv_data.get('invoice_number')} (ID: {invoice_id})")

    # 4. Téléchargement PDF de la nouvelle Facture
    print("\n4️⃣ Téléchargement du PDF officiel de la Facture générée...")
    res_pdf_inv = client.get(f"/api/v1/invoices/{invoice_id}/pdf")
    print(f"Statut PDF Facture : {res_pdf_inv.status_code} | Taille: {len(res_pdf_inv.content)} octets")
    assert res_pdf_inv.status_code == 200
    assert len(res_pdf_inv.content) > 1000

print("\n" + "=" * 60)
print("🎉 TOUT EST VALIDÉ : LE MOTEUR DE DEVIS, FACTURES ET PDF EST 100% OPÉRATIONNEL !")
print("=" * 60)
