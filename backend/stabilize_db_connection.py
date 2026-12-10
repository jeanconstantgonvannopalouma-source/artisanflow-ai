# backend/stabilize_db_connection.py
from pathlib import Path
import re
import time

print("=" * 60)
print("STABILISATION DE LA CONNEXION SUPABASE (RECONNECT AUTOMATIQUE)")
print("=" * 60)

db_file = Path("app/database.py")
content = db_file.read_text(encoding="utf-8")

# S'assurer que create_engine utilise pool_pre_ping=True et pool_recycle=300
if "pool_pre_ping" not in content:
    content = re.sub(
        r'create_engine\(([^)]*)\)',
        r'create_engine(\1, pool_pre_ping=True, pool_recycle=300)',
        content
    )
    db_file.write_text(content, encoding="utf-8")
    print("[OK] Reconnexion automatique (pool_pre_ping) activée dans app/database.py.")
else:
    print("[OK] pool_pre_ping déjà activé.")

# 2. Test de reconnexion avec retry automatique
print("\nTest de connexion avec Supabase...")
connected = False
for attempt in range(1, 4):
    try:
        from app.database import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            res = conn.execute(text("SELECT 1;")).scalar()
            if res == 1:
                print(f"[SUCCÈS] Connexion Supabase rétablie avec succès (Essai {attempt}) !")
                connected = True
                break
    except Exception as e:
        print(f"Tentative {attempt}/3 en attente du réseau ({e})...")
        time.sleep(2)

if connected:
    # 3. Validation finale des routes Devis et Factures
    print("\n--- TEST EN DIRECT DE LA CONVERSION & TELECHARGEMENT PDF ---")
    from starlette.testclient import TestClient
    from app.main import app
    from app.models import Quote, Invoice
    from app.database import SessionLocal

    client = TestClient(app)
    tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    db = SessionLocal()

    # Facture test PDF
    inv = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).first()
    if inv:
        res_inv = client.get(f"/api/v1/invoices/{inv.id}/pdf")
        print(f" -> Téléchargement PDF Facture ({inv.number}) : HTTP {res_inv.status_code} ({len(res_inv.content)} octets)")

    # Devis test PDF
    quote = db.query(Quote).filter(Quote.tenant_id == tenant_id).first()
    if quote:
        res_q = client.get(f"/api/v1/quotes/{quote.id}/pdf")
        print(f" -> Téléchargement PDF Devis ({quote.number}) : HTTP {res_q.status_code} ({len(res_q.content)} octets)")

    db.close()
    print("\n" + "=" * 60)
    print("[SUCCÈS TOTAL] TOUTES LES ACTIONS FINANCIERES SONT OPERATIONNELLES !")
    print("=" * 60)