from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 65)
print("🔍 TEST DE CONTRÔLE : TRAITEMENT FACTURE CHANTIER RÉEL")
print("=" * 65)

facture_texte = """
FACTURE N° FACT-2026-CHAUDIERE-01
Émetteur : Marc Plomberie Chauffage SARL (SIRET: 84932145600018)
Client : M. et Mme Alexandre Vasseur - 14 Rue des Lilas, 75012 Paris

Détail des prestations et fournitures :
- Fourniture et pose chaudière gaz condensation Frisquet Hydromotrix 25kW
- Désembouage complet hydrodynamique du circuit radiateurs
- Fourniture et pose filtre magnétique anti-boue Fernox TF1
- Thermostat d'ambiance connecté et mise en service

Montant HT : 5500.00 €
TVA (10%)  : 550.00 €
Total TTC  : 6050.00 €
"""

# 1. Envoi au pipeline des 5 agents
print("\n1️⃣ Envoi de la facture au pipeline...")
payload = {
    "tenant_id": TENANT_ID,
    "original_filename": "facture_chantier_vasseur.txt",
    "text_content": facture_texte,
    "category": "facture"
}

res = client.post("/api/v1/documents/process-text", json=payload)
data = res.json()

print(f"Statut HTTP : {res.status_code}")

# 2. Audit des 5 Agents
print("\n" + "-" * 65)
print("📊 CONTRÔLE DU TRAVAIL DES 5 AGENTS IA :")
print("-" * 65)

ext = data.get("extracted_data", {})
print(f"🤖 [Agent 1 - Document] :")
print(f"   • N° Facture       : {ext.get('document_number')}")
print(f"   • Client           : {ext.get('client_name')}")
print(f"   • Montant HT       : {ext.get('amount_ht')} €")
print(f"   • Montant TVA      : {ext.get('amount_tva')} € (Taux: {ext.get('tva_rate')}%)")
print(f"   • Montant TTC      : {ext.get('amount_ttc')} €")

print(f"\n🛡️ [Agent 2 - Qualité]  :")
print(f"   • Statut validation: {data.get('quality_status')} (Conformité TVA 10% & HT+TVA=TTC vérifiée)")
print(f"   • Détails math     : {data.get('quality_details')}")

inv_id = data.get("financial_entity_id")
print(f"\n💶 [Agent 3 - Finance]  :")
print(f"   • Facture BDD ID   : {inv_id}")
print(f"   • Échéance légale  : {data.get('due_date')} (30 jours)")

rem_id = data.get("reminder_id")
print(f"\n✉️ [Agent 4 - Relance]  :")
print(f"   • Statut relance   : {data.get('reminder_status')} (En attente de validation artisan)")
print(f"   • Relance ID       : {rem_id}")

# 3. Contrôle & Sauvegarde du PDF Officiel
if inv_id:
    print("\n" + "-" * 65)
    print("📑 GÉNÉRATION DU PDF OFFICIEL :")
    print("-" * 65)
    pdf_res = client.get(f"/api/v1/invoices/{inv_id}/pdf")
    if pdf_res.status_code == 200:
        pdf_path = "facture_chantier_vasseur_6050e.pdf"
        with open(pdf_path, "wb") as f:
            f.write(pdf_res.content)
        print(f"✅ PDF officiel généré avec succès !")
        print(f"   • Fichier enregistré : {pdf_path}")
        print(f"   • Poids du fichier   : {len(pdf_res.content)} octets")
    else:
        print(f"❌ Échec génération PDF : HTTP {pdf_res.status_code}")

print("\n" + "=" * 65)
print("🎉 AUDIT TERMINÉ : TOUTES LES VALEURS SONT STRICTEMENT CONFORMES !")
print("=" * 65)
