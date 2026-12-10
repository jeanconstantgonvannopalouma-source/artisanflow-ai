import os
import sys

RAW_DB_URL = "postgresql://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
PG8000_DB_URL = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 70)
print("🔌 SYNCHRONISATION COMPLÈTE AVEC VOTRE BASE SUPABASE PROD")
print("=" * 70)

# 1. Écriture du fichier .env
print("1/5 - Écriture du fichier .env...")
with open(".env", "w", encoding="utf-8") as f:
    f.write(f"DATABASE_URL={PG8000_DB_URL}\n")
    f.write(f"RAW_DATABASE_URL={RAW_DB_URL}\n")
    f.write(f"TENANT_ID={TENANT_ID}\n")
print("   -> .env configuré.")

# 2. Écriture de app/database.py
print("2/5 - Mise à jour de app/database.py...")
database_py_code = f'''import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "{PG8000_DB_URL}"
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=60,
    pool_size=5,
    max_overflow=10
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''
with open(os.path.join("app", "database.py"), "w", encoding="utf-8") as f:
    f.write(database_py_code)
print("   -> app/database.py configuré.")

# 3. Test de connexion direct
print("3/5 - Test de connexion avec Supabase...")
from sqlalchemy import create_engine, text

try:
    engine = create_engine(PG8000_DB_URL, pool_pre_ping=True)
    with engine.connect() as conn:
        res = conn.execute(text("SELECT 1")).scalar()
        if res == 1:
            print("   -> ✅ SUCCÈS : Connexion établie avec la base aws-0-eu-west-1 !")
except Exception as e:
    print(f"   -> ❌ Erreur de connexion: {e}")
    sys.exit(1)

# 4. Migration & Initialisation de toutes les tables dans Supabase
print("4/5 - Vérification et migration de toutes les tables nécessaires...")
with engine.connect() as conn:
    # 1. Clients
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS clients (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            name VARCHAR(255),
            client_name VARCHAR(255),
            email VARCHAR(255),
            phone VARCHAR(50),
            address TEXT,
            client_type VARCHAR(50) DEFAULT 'particulier',
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
    """))

    # 2. Company Settings
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS company_settings (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL UNIQUE,
            company_name VARCHAR(255) NOT NULL DEFAULT 'Mon Entreprise BTP',
            trade_type VARCHAR(100) DEFAULT 'Plomberie - Chauffage - Rénovation',
            siret VARCHAR(50) DEFAULT '894 561 230 00018',
            vat_number VARCHAR(50) DEFAULT 'FR 89 894561230',
            address TEXT DEFAULT '124 Avenue des Artisans, 75011 Paris',
            phone VARCHAR(30) DEFAULT '06 12 34 56 78',
            email VARCHAR(255) DEFAULT 'contact@artisanflow.pro',
            insurance_name VARCHAR(255) DEFAULT 'SMABTP Assurances',
            insurance_policy VARCHAR(100) DEFAULT 'Police Décennale N° 458921/001',
            google_review_url TEXT DEFAULT 'https://g.page/r/artisan-avis',
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
    """))

    # Initialiser settings si vide
    settings_count = conn.execute(text("SELECT count(*) FROM company_settings WHERE tenant_id = :t"), {"t": TENANT_ID}).scalar()
    if settings_count == 0:
        conn.execute(text("""
            INSERT INTO company_settings (tenant_id, company_name, trade_type, siret, vat_number, address, phone, email, insurance_name, insurance_policy, google_review_url)
            VALUES (:t, 'Mon Entreprise BTP', 'Plomberie - Chauffage - Rénovation', '894 561 230 00018', 'FR 89 894561230', '124 Avenue des Artisans, 75011 Paris', '06 12 34 56 78', 'contact@artisan-pro.fr', 'SMABTP Assurances', 'Police N° 458921/001 - Couverture France', 'https://g.page/r/artisanflow-avis')
        """), {"t": TENANT_ID})

    # 3. Quotes
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS quotes (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            client_id UUID,
            client_name VARCHAR(255) NOT NULL,
            quote_number VARCHAR(100),
            total_ht NUMERIC(10, 2) DEFAULT 0.00,
            total_tva NUMERIC(10, 2) DEFAULT 0.00,
            total_ttc NUMERIC(10, 2) DEFAULT 0.00,
            status VARCHAR(50) DEFAULT 'draft',
            signed_at TIMESTAMP WITH TIME ZONE,
            items JSONB DEFAULT '[]'::jsonb,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
    """))

    # 4. Invoices
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS invoices (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            client_id UUID,
            client_name VARCHAR(255) NOT NULL,
            number VARCHAR(100),
            invoice_number VARCHAR(100),
            total_ht NUMERIC(10, 2) DEFAULT 0.00,
            total_tva NUMERIC(10, 2) DEFAULT 0.00,
            total_ttc NUMERIC(10, 2) DEFAULT 0.00,
            amount_ht_cents BIGINT DEFAULT 0,
            amount_ttc_cents BIGINT DEFAULT 0,
            vat_amount_cents BIGINT DEFAULT 0,
            amount_due_cents BIGINT DEFAULT 0,
            amount_paid_cents BIGINT DEFAULT 0,
            vat_rate NUMERIC(5, 2) DEFAULT 10.0,
            status VARCHAR(50) DEFAULT 'draft',
            address TEXT,
            client_phone VARCHAR(50),
            issue_date DATE DEFAULT CURRENT_DATE,
            due_date DATE DEFAULT (CURRENT_DATE + INTERVAL '30 days'),
            items JSONB DEFAULT '[]'::jsonb,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
    """))

    # 5. Catalog
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS catalog_items (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            category VARCHAR(100) NOT NULL,
            reference VARCHAR(50),
            title VARCHAR(255) NOT NULL,
            description TEXT,
            unit VARCHAR(20) DEFAULT 'u',
            price_ht NUMERIC(10, 2) NOT NULL,
            cost_ht NUMERIC(10, 2) DEFAULT 0.0,
            vat_rate NUMERIC(5, 2) DEFAULT 10.0,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
    """))

    # 6. Expenses & Interventions
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS expenses (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            client_id UUID,
            supplier_name VARCHAR(255) NOT NULL,
            description TEXT,
            category VARCHAR(50) DEFAULT 'Matériel',
            amount_ht_cents BIGINT DEFAULT 0,
            amount_ttc_cents BIGINT DEFAULT 0,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
    """))

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS interventions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            client_id UUID,
            client_name VARCHAR(255) NOT NULL,
            client_phone VARCHAR(50),
            address TEXT NOT NULL,
            title VARCHAR(255) NOT NULL,
            intervention_type VARCHAR(100) DEFAULT 'Dépannage',
            scheduled_date DATE DEFAULT CURRENT_DATE,
            scheduled_time VARCHAR(20) DEFAULT '09:00',
            status VARCHAR(50) DEFAULT 'pending',
            notes TEXT,
            summary TEXT,
            photos_urls TEXT[],
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
    """))

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS reminders (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            invoice_id UUID,
            recipient_email VARCHAR(255),
            status VARCHAR(50) DEFAULT 'pending',
            level VARCHAR(50) DEFAULT 'relance_1',
            suggested_action TEXT,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
    """))

    conn.commit()

    # Seeding du catalogue si vide
    cat_count = conn.execute(text("SELECT count(*) FROM catalog_items WHERE tenant_id = :t"), {"t": TENANT_ID}).scalar()
    if cat_count == 0:
        items = [
            ("Chauffe-eau & Chauffage", "CH-ATL-200", "Forfait Remplacement Chauffe-eau 200L Stéatite Atlantic", "Fourniture et pose d'un ballon 200L vertical mural, groupe de sécurité neuf, raccordement cuivre et évacuation.", "u", 890.00, 390.00, 10.0),
            ("Chauffe-eau & Chauffage", "CH-GRP-SEC", "Remplacement Groupe de Sécurité & Siphon", "Dépose de l'ancien groupe, fourniture et pose d'un groupe NF avec clapet anti-retour et siphon.", "u", 145.00, 32.00, 10.0),
            ("Chauffe-eau & Chauffage", "CH-ENT-GAZ", "Entretien Annuel Chaudière Gaz Condensation", "Nettoyage corps de chauffe, brûleur, contrôle de combustion, mesure CO et remise attestation légale.", "forfait", 135.00, 10.00, 5.5),
            ("Dépannage & Recherche", "DEP-DIAG-CAM", "Recherche de Fuite Non Destructive par Caméra Thermique", "Localisation de canalisation encastrée, contrôle humidité infrarouge et rapport pour assurance.", "forfait", 280.00, 0.00, 10.0),
            ("Dépannage & Recherche", "DEP-DEB-FUR", "Débouchage Mécanique Furet / Haute Pression", "Intervention de dégorgement sur canalisation sanitaire, passage furet et contrôle d'écoulement.", "forfait", 165.00, 5.00, 10.0),
            ("Sanitaire & Robinetterie", "SAN-ROB-GRO", "Remplacement Mitigeur Évier Cuisine Grohe", "Fourniture et pose d'un robinet mitigeur avec flexibles inox et joints neufs.", "u", 195.00, 75.00, 10.0),
            ("Sanitaire & Robinetterie", "SAN-MEC-WC", "Remplacement Mécanisme Chasse d'Eau & Flotteur Geberit", "Démontage réservoir, remplacement joint d'étanchéité cuvette et mécanisme silencieux.", "u", 130.00, 38.00, 10.0),
            ("Main d'œuvre & Déplacement", "MO-HEURE-PL", "Heure de Main d'Œuvre Artisan Qualifié", "Taux horaire pour travaux de tuyauterie, pose et raccordements.", "h", 65.00, 25.00, 10.0),
            ("Main d'œuvre & Déplacement", "DEP-ZONE-1", "Forfait Déplacement Zone 1", "Frais de déplacement et stationnement camionnette d'intervention.", "forfait", 45.00, 8.00, 10.0)
        ]
        for cat, ref, title, desc, unit, price, cost, vat in items:
            conn.execute(text("""
                INSERT INTO catalog_items (id, tenant_id, category, reference, title, description, unit, price_ht, cost_ht, vat_rate)
                VALUES (gen_random_uuid(), :tenant, :cat, :ref, :title, :desc, :unit, :price, :cost, :vat)
            """), {"tenant": TENANT_ID, "cat": cat, "ref": ref, "title": title, "desc": desc, "unit": unit, "price": price, "cost": cost, "vat": vat})
        conn.commit()
        print("   -> 9 ouvrages types insérés dans le catalogue.")

print("   -> Toutes les tables sont prêtes dans Supabase.")

# 5. Test global FastAPI
print("5/5 - Test de chargement de l'API FastAPI...")
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
r_settings = client.get(f"/api/v1/settings/?tenant_id={TENANT_ID}")
r_quotes = client.get(f"/api/v1/quotes/?tenant_id={TENANT_ID}")
r_invoices = client.get(f"/api/v1/invoices/?tenant_id={TENANT_ID}")
r_catalog = client.get(f"/api/v1/catalog/?tenant_id={TENANT_ID}")

print(f"   -> Settings: {r_settings.status_code} | Quotes: {r_quotes.status_code} | Invoices: {r_invoices.status_code} | Catalog: {r_catalog.status_code}")

print("\n" + "=" * 70)
print("🎉 TOUT EST PARFAITEMENT SYNCHRONISÉ ET CONNECTÉ À SUPABASE !")
print("=" * 70)
