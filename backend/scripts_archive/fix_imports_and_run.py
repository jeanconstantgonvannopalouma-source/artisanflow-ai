# backend/fix_imports_and_run.py
from pathlib import Path
import re

print("=" * 60)
print("NETTOYAGE DES IMPORTS ET ENUMS")
print("=" * 60)

# 1. Ajouter ReminderStatus et InvoiceStatus dans app/models.py
models_path = Path("app/models.py")
models_content = models_path.read_text(encoding="utf-8")

enum_definitions = '''
from enum import Enum

class ReminderStatus(str, Enum):
    draft = "draft"
    prepared = "prepared"
    approved = "approved"
    sent = "sent"
    cancelled = "cancelled"
    pending = "pending"

class InvoiceStatus(str, Enum):
    draft = "draft"
    provisoire = "provisoire"
    sent = "sent"
    paid = "paid"
    payee = "payee"
    overdue = "overdue"
    cancelled = "cancelled"
'''

if "class ReminderStatus" not in models_content:
    models_content = enum_definitions + "\n" + models_content
    models_path.write_text(models_content, encoding="utf-8")
    print("[OK] Enum ReminderStatus et InvoiceStatus ajoutés à app/models.py")

# 2. Scanner tous les fichiers .py dans app/ et corriger les imports obsolètes
app_dir = Path("app")
py_files = list(app_dir.rglob("*.py"))

for py_file in py_files:
    if py_file.name == "models.py":
        continue
    content = py_file.read_text(encoding="utf-8")
    original = content

    # Remplacer 'from app.models.database import' ou 'from app.models.xyz import'
    content = re.sub(r'from\s+app\.models\.[a-zA-Z0-9_]+\s+import', 'from app.models import', content)
    content = re.sub(r'import\s+app\.models\.[a-zA-Z0-9_]+', 'import app.models', content)

    if content != original:
        py_file.write_text(content, encoding="utf-8")
        print(f"[OK] Imports corrigés dans : {py_file}")

# 3. Lancer le test d'ingestion par l'Agent CEO
print("\n--- TEST D'INGESTION PAR L'AGENT CEO ---")
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
payload = {
    "text": "Facture pour Jean Dupont, 12 Rue de la Paix, forfait fuite 120€ HT, main oeuvre 50€ HT, TVA 10%",
    "tenant_id": "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
}
res = client.post("/api/v1/documents/process-text", json=payload)
print(f"Code HTTP: {res.status_code}")
print(f"Résultat: {res.json()}")

if res.status_code == 200 and res.json().get("status") == "success":
    print("\n" + "=" * 60)
    print("[SUCCÈS TOTAL] L'IA a généré la facture avec succès !")
    print("=" * 60)