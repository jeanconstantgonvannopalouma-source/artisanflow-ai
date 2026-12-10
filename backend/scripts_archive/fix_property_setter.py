# backend/fix_property_setter.py
from pathlib import Path
import re

print("=" * 60)
print("AJOUT DU SETTER SUR CLIENT_NAME DANS MODELS.PY")
print("=" * 60)

# 1. Ajouter le setter dans app/models.py
models_path = Path("app/models.py")
content = models_path.read_text(encoding="utf-8")

# Remplacer la property client_name pour y ajouter son setter
old_prop = """    @property
    def client_name(self):
        return self.name"""

new_prop = """    @property
    def client_name(self):
        return self.name or getattr(self, "company_name", None) or "Client"

    @client_name.setter
    def client_name(self, value):
        self.name = value"""

if old_prop in content:
    content = content.replace(old_prop, new_prop)
    models_path.write_text(content, encoding="utf-8")
    print("[OK] Setter ajouté à app/models.py !")
else:
    # Si le bloc est légèrement différent, on s'assure qu'un setter existe
    if "@property" in content and "def client_name" in content:
        content = re.sub(
            r'def client_name\(self\):\s+return self\.name',
            'def client_name(self):\n        return self.name\n\n    @client_name.setter\n    def client_name(self, value):\n        self.name = value',
            content
        )
        models_path.write_text(content, encoding="utf-8")
        print("[OK] Setter injecté par regex dans app/models.py !")

# 2. Sécuriser app/agents/ceo_agent.py en passant name directement
agent_path = Path("app/agents/ceo_agent.py")
agent_code = agent_path.read_text(encoding="utf-8")
# Retirer client_name=client_name lors de l'appel Client(...)
agent_code = agent_code.replace("client_name=client_name,", "")
agent_path.write_text(agent_code, encoding="utf-8")
print("[OK] app/agents/ceo_agent.py nettoyé.")

# 3. Test de validation immédiat de l'IA
print("\n--- TEST D'EXECUTION DE L'AGENT CEO ---")
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
payload = {
    "text": "Facture pour Jean Dupont, 12 Rue de la Paix, forfait fuite 120€ HT, main oeuvre 50€ HT, TVA 10%",
    "tenant_id": "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
}
res = client.post("/api/v1/documents/process-text", json=payload)
print(f"Statut HTTP : {res.status_code}")
print(f"Réponse : {res.json()}")