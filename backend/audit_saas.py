import json
from decimal import Decimal
from datetime import datetime
from sqlalchemy import create_engine, text
from fastapi.testclient import TestClient
from app.main import app

DATABASE_URL = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
engine = create_engine(DATABASE_URL)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("==================================================")
print("      AUDIT GLOBAL DE SANTÉ - ARTISANFLOW AI     ")
print("==================================================")

# 1. Vérification des Tables PostgreSQL
print("\n[1/4] Audit des tables dans Supabase...")
tables_to_check = ["company_settings", "clients", "quotes", "invoices", "catalog_items", "interventions"]
with engine.connect() as conn:
    for t in tables_to_check:
        try:
            res = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            print(f"  ✓ Table '{t}': OK ({res} enregistrements)")
        except Exception as e:
            print(f"  ⚠ Table '{t}': Non trouvée ou erreur ({e})")

# 2. Vérification des paramètres de l'artisan (Taux horaire, Marge, Entreprise)
print("\n[2/4] Audit du profil artisan / entreprise...")
with engine.connect() as conn:
    try:
        profile = conn.execute(text("""
            SELECT company_name, trade, hourly_rate_cents, margin_target_pct, siren, decennial_policy 
            FROM company_settings WHERE tenant_id = :tenant_id LIMIT 1
        """), {"tenant_id": TENANT_ID}).mappings().first()
        if profile:
            hr = (profile.get('hourly_rate_cents') or 6000) / 100.0
            print(f"  ✓ Entreprise       : {profile.get('company_name', 'Non défini')}")
            print(f"  ✓ Corps de métier  : {profile.get('trade', 'Plomberie / Chauffage')}")
            print(f"  ✓ Taux horaire MO  : {hr:.2f} € HT/h")
            print(f"  ✓ Marge cible      : {profile.get('margin_target_pct', 35)} %")
            print(f"  ✓ SIRET/SIREN      : {profile.get('siren', 'Non renseigné')}")
        else:
            print("  ℹ Aucun profil spécifique pour ce tenant. Utilisation des valeurs par défaut.")
    except Exception as e:
        print(f"  ⚠ Erreur lecture profil: {e}")

# 3. Test des Endpoints API
print("\n[3/4] Test des Endpoints REST...")
client = TestClient(app)

endpoints = [
    ("GET", "/health"),
    ("GET", f"/api/v1/quotes/?tenant_id={TENANT_ID}"),
    ("GET", f"/api/v1/invoices/?tenant_id={TENANT_ID}"),
    ("GET", f"/api/v1/clients/?tenant_id={TENANT_ID}"),
    ("GET", f"/api/v1/settings/?tenant_id={TENANT_ID}")
]

for method, path in endpoints:
    try:
        if method == "GET":
            r = client.get(path)
        print(f"  ✓ {method} {path.split('?')[0]} -> Statut {r.status_code}")
    except Exception as e:
        print(f"  ⚠ {method} {path} -> Échec ({e})")

# 4. Test du Cycle de Vie Complet (Création Devis -> Signature -> Facture d'acompte 30%)
print("\n[4/4] Test du cycle complet Devis -> Signature -> Acompte...")
try:
    # A. Création Devis
    quote_res = client.post(f"/api/v1/quotes/?tenant_id={TENANT_ID}", json={
        "client_name": "Test Validation Artisan",
        "client_address": "8 Rue de la Paix, 75002 Paris",
        "items": [
            {
                "reference": "MO-TEST",
                "title": "Main d'œuvre Plomberie",
                "quantity": 2,
                "unit": "h",
                "unit_price_ht": 60.0,
                "cost_ht": 25.0,
                "vat_rate": 10.0,
                "total_ht": 120.0
            }
        ]
    })
    assert quote_res.status_code == 200, f"Erreur devis: {quote_res.text}"
    quote_data = quote_res.json()
    quote_id = quote_data["id"]
    print(f"  ✓ Devis créé : ID={quote_id} ({quote_data['quote_number']}) - Total TTC: {quote_data['total_ttc']} €")

    # B. Signature
    sign_res = client.post(f"/api/v1/quotes/{quote_id}/sign")
    assert sign_res.status_code == 200, f"Erreur signature: {sign_res.text}"
    print(f"  ✓ Devis signé numériquement avec succès !")

    # C. Génération Acompte 30%
    dep_res = client.post(f"/api/v1/quotes/{quote_id}/generate-deposit")
    assert dep_res.status_code == 200, f"Erreur acompte: {dep_res.text}"
    dep_data = dep_res.json()
    print(f"  ✓ Facture d'acompte générée : {dep_data['invoice_number']} - Montant: {dep_data['deposit_ttc']} € TTC")

except Exception as e:
    print(f"  ⚠ Échec du cycle: {e}")

print("\n==================================================")
print("             RÉSULTAT DU CONTRÔLE                ")
print("==================================================")
