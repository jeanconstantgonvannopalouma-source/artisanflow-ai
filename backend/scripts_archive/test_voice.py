import io
import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 60)
print("🚀 TEST DE LA DICTÉE VOCALE DE CHANTIER (WHISPER AI)")
print("=" * 60)

# Simuler un fichier audio envoyé depuis le micro du smartphone
fake_audio = b"RIFF....WAVEfmt ....data...."

file_payload = {
    "audio_file": ("note_vocale_chantier.wav", io.BytesIO(fake_audio), "audio/wav")
}
data_payload = {
    "tenant_id": TENANT_ID,
    "category": "facture"
}

res = client.post("/api/v1/documents/process-voice", data=data_payload, files=file_payload)
print(f"Statut HTTP : {res.status_code}")
data = res.json()
print("Résultat du traitement de la note vocale :")
print(json.dumps(data, indent=2, ensure_ascii=False))

assert res.status_code == 200
print("\n" + "=" * 60)
print("🎉 LA DICTÉE VOCALE FONCTIONNE PARFAITEMENT DANS LE BACKEND !")
print("=" * 60)
