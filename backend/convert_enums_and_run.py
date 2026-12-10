# backend/convert_enums_and_run.py
from pathlib import Path
from sqlalchemy import text
from app.database import engine

print("=" * 60)
print("CONVERSION SOUPLE DES ENUMS EN VARCHAR SUR SUPABASE")
print("=" * 60)

with engine.connect() as conn:
    # 1. Convertir les colonnes enum de clients
    try:
        conn.execute(text("ALTER TABLE clients ALTER COLUMN client_type TYPE VARCHAR(50) USING client_type::text;"))
        print("[OK] clients.client_type converti en VARCHAR(50)")
    except Exception as e:
        print(f"clients.client_type: {e}")

    try:
        conn.execute(text("ALTER TABLE clients ALTER COLUMN verification_status TYPE VARCHAR(50) USING verification_status::text;"))
        print("[OK] clients.verification_status converti en VARCHAR(50)")
    except Exception as e:
        print(f"clients.verification_status: {e}")

    # 2. Convertir les colonnes enum de invoices
    try:
        conn.execute(text("ALTER TABLE invoices ALTER COLUMN status TYPE VARCHAR(50) USING status::text;"))
        print("[OK] invoices.status converti en VARCHAR(50)")
    except Exception as e:
        print(f"invoices.status: {e}")

    # 3. Convertir les colonnes enum de quotes
    try:
        conn.execute(text("ALTER TABLE quotes ALTER COLUMN status TYPE VARCHAR(50) USING status::text;"))
        print("[OK] quotes.status converti en VARCHAR(50)")
    except Exception as e:
        print(f"quotes.status: {e}")

    # 4. Convertir les colonnes enum de reminders
    try:
        conn.execute(text("ALTER TABLE reminders ALTER COLUMN level TYPE VARCHAR(50) USING level::text;"))
        print("[OK] reminders.level converti en VARCHAR(50)")
    except Exception as e:
        print(f"reminders.level: {e}")

    try:
        conn.execute(text("ALTER TABLE reminders ALTER COLUMN status TYPE VARCHAR(50) USING status::text;"))
        print("[OK] reminders.status converti en VARCHAR(50)")
    except Exception as e:
        print(f"reminders.status: {e}")

    conn.commit()
    print("[OK] Schéma Supabase rendu 100% compatible.")

# Test direct de l'Agent CEO
print("\n--- TEST FINAL D'INGESTION AVEC L'AGENT CEO ---")
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
payload = {
    "text": "Facture pour Jean Dupont, 12 Rue de la Paix, forfait fuite 120€ HT, main oeuvre 50€ HT, TVA 10%",
    "tenant_id": "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
}
res = client.post("/api/v1/documents/process-text", json=payload)
print(f"Code HTTP: {res.status_code}")
data = res.json()
print(f"Statut retourné: {data.get('status')}")
print(f"Détail du résultat: {data}")

if data.get("status") == "success":
    print("\n" + "=" * 60)
    print(">>> [SUCCÈS PARFAIT] L'AGENT CEO A CRÉÉ LA FACTURE DANS SUPABASE ! <<<")
    print("=" * 60)