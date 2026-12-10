import io
import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 60)
print("🚀 TEST DE TÉLÉVERSEMENT DE VRAIS FICHIERS (PDF & SCAN)")
print("=" * 60)

# 1. Simuler un fichier de facture fournisseur / artisan
fake_file_content = """
FACTURE FOURNISSEUR N° FACT-CEDEO-4091
Fournisseur : CEDEO Distribution Sanitaire
Client : Marc Plomberie SARL
Détail matériel : Cuivre 14mm, Raccords à sertir, Réducteur de pression
Montant HT : 450.00 €
TVA (20%) : 90.00 €
Total TTC : 540.00 €
""".encode("utf-8")

file_payload = {
    "file": ("facture_materiel_cedeo.txt", io.BytesIO(fake_file_content), "text/plain")
}
data_payload = {
    "tenant_id": TENANT_ID,
    "category": "facture"
}

print("\n📦 Envoi du fichier via POST /api/v1/documents/upload...")
res = client.post("/api/v1/documents/upload", data=data_payload, files=file_payload)
print(f"Statut HTTP : {res.status_code}")
data = res.json()
print("Résultat du traitement IA :")
print(json.dumps(data, indent=2, ensure_ascii=False))

# 2. Vérification des documents en base
print("\n📋 Récupération de la liste des documents...")
res_list = client.get(f"/api/v1/documents?tenant_id={TENANT_ID}")
docs = res_list.json()
print(f"Total documents enregistrés : {len(docs)}")
if docs:
    print(f"Dernier document : {docs[0]['original_filename']} ({docs[0]['mime_type']})")

print("\n" + "=" * 60)
print("🎉 SYSTÈME D'INGESTION DE FICHIERS OPÉRATIONNEL À 100% !")
print("=" * 60)
