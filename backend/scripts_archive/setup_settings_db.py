import json
from sqlalchemy import create_engine, text

DATABASE_URL = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
engine = create_engine(DATABASE_URL)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("1. Mise à niveau du schéma PostgreSQL (company_settings & catalog_items)...")

with engine.begin() as conn:
    # 1. Vérification et colonnes pour company_settings
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS company_settings (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL UNIQUE,
            company_name VARCHAR(255) DEFAULT 'Mon Entreprise Artisan',
            trade VARCHAR(100) DEFAULT 'Plomberie - Chauffage',
            hourly_rate_ht NUMERIC(10,2) DEFAULT 65.00,
            hourly_rate_cents BIGINT DEFAULT 6500,
            margin_target_pct NUMERIC(5,2) DEFAULT 35.00,
            default_vat_rate NUMERIC(5,2) DEFAULT 10.00,
            address TEXT DEFAULT '15 Rue des Artisans, 75011 Paris',
            phone VARCHAR(50) DEFAULT '01 42 68 00 00',
            email VARCHAR(255) DEFAULT 'contact@artisanflow.fr',
            siren VARCHAR(50) DEFAULT '921 458 712',
            siret VARCHAR(50) DEFAULT '921 458 712 00018',
            rcs_city VARCHAR(100) DEFAULT 'Paris',
            vat_number VARCHAR(50) DEFAULT 'FR 32 921458712',
            decennial_insurance_name VARCHAR(255) DEFAULT 'AXA Assurances Pro',
            decennial_policy VARCHAR(255) DEFAULT 'POL-DEC-8849201',
            decennial_coverage_area VARCHAR(255) DEFAULT 'France Métropolitaine',
            bank_name VARCHAR(100) DEFAULT 'Crédit Agricole',
            iban VARCHAR(100) DEFAULT 'FR76 1820 6002 0001 2345 6789 012',
            bic VARCHAR(20) DEFAULT 'AGRIFRPP',
            google_review_url TEXT DEFAULT '',
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        );
    """))

    # Colonnes additionnelles au cas où la table existait déjà
    alter_cols = [
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS trade VARCHAR(100) DEFAULT 'Plomberie - Chauffage';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS hourly_rate_ht NUMERIC(10,2) DEFAULT 65.00;",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS hourly_rate_cents BIGINT DEFAULT 6500;",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS margin_target_pct NUMERIC(5,2) DEFAULT 35.00;",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS default_vat_rate NUMERIC(5,2) DEFAULT 10.00;",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS address TEXT DEFAULT '15 Rue des Artisans, 75011 Paris';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS phone VARCHAR(50) DEFAULT '01 42 68 00 00';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS email VARCHAR(255) DEFAULT 'contact@artisanflow.fr';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS siren VARCHAR(50) DEFAULT '921 458 712';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS siret VARCHAR(50) DEFAULT '921 458 712 00018';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS rcs_city VARCHAR(100) DEFAULT 'Paris';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS vat_number VARCHAR(50) DEFAULT 'FR 32 921458712';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS decennial_insurance_name VARCHAR(255) DEFAULT 'AXA Assurances Pro';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS decennial_policy VARCHAR(255) DEFAULT 'POL-DEC-8849201';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS decennial_coverage_area VARCHAR(255) DEFAULT 'France Métropolitaine';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS bank_name VARCHAR(100) DEFAULT 'Crédit Agricole';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS iban VARCHAR(100) DEFAULT 'FR76 1820 6002 0001 2345 6789 012';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS bic VARCHAR(20) DEFAULT 'AGRIFRPP';",
        "ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS google_review_url TEXT DEFAULT '';"
    ]
    for ac in alter_cols:
        try:
            conn.execute(text(ac))
        except Exception:
            pass

    # Insertion ou mise à jour du profil par défaut pour le tenant actif
    conn.execute(text("""
        INSERT INTO company_settings (
            tenant_id, company_name, trade, hourly_rate_ht, hourly_rate_cents, margin_target_pct,
            default_vat_rate, address, phone, email, siren, siret, rcs_city, vat_number,
            decennial_insurance_name, decennial_policy, decennial_coverage_area, bank_name, iban, bic
        )
        VALUES (
            :tenant_id, 'Dupont Chauffage & Rénovation', 'Plomberie - Chauffage', 70.00, 7000, 35.00,
            10.00, '15 Rue des Artisans, 75011 Paris', '01 42 68 00 00', 'contact@dupont-plomberie.fr',
            '921 458 712', '921 458 712 00018', 'Paris', 'FR 32 921458712',
            'AXA Assurances Pro', 'POL-DEC-8849201', 'France Métropolitaine', 'Crédit Agricole',
            'FR76 1820 6002 0001 2345 6789 012', 'AGRIFRPP'
        )
        ON CONFLICT (tenant_id) DO UPDATE SET
            trade = EXCLUDED.trade,
            hourly_rate_ht = COALESCE(company_settings.hourly_rate_ht, EXCLUDED.hourly_rate_ht),
            margin_target_pct = COALESCE(company_settings.margin_target_pct, EXCLUDED.margin_target_pct),
            decennial_insurance_name = COALESCE(company_settings.decennial_insurance_name, EXCLUDED.decennial_insurance_name),
            decennial_policy = COALESCE(company_settings.decennial_policy, EXCLUDED.decennial_policy);
    """), {"tenant_id": TENANT_ID})

    # 2. Table catalog_items
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS catalog_items (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            reference VARCHAR(50),
            title VARCHAR(255) NOT NULL,
            description TEXT DEFAULT '',
            category VARCHAR(50) DEFAULT 'fourniture',
            unit VARCHAR(20) DEFAULT 'u',
            unit_price_ht NUMERIC(10,2) NOT NULL DEFAULT 0.00,
            cost_ht NUMERIC(10,2) DEFAULT 0.00,
            vat_rate NUMERIC(5,2) DEFAULT 10.00,
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        );
    """))

    # Initialiser quelques articles réels de démonstration si le catalogue est vide
    cnt_cat = conn.execute(text("SELECT COUNT(*) FROM catalog_items WHERE tenant_id = :tenant_id"), {"tenant_id": TENANT_ID}).scalar()
    if cnt_cat == 0:
        demo_items = [
            ("CH-ATL-200", "Chauffe-eau Atlantic 200L Stéatite vertical mural", "Fourniture du ballon garanti 5 ans", "fourniture", "u", 620.00, 380.00, 10.00),
            ("GS-3/4", "Groupe de sécurité droit 3/4 avec siphon NF", "Fourniture groupe neuf et garde d'air", "fourniture", "u", 45.00, 18.00, 10.00),
            ("MO-PLOMB", "Main d'œuvre Plomberie / Chauffage (taux horaire)", "Dépose, pose et raccordements par artisan qualifié", "main_d_oeuvre", "h", 70.00, 25.00, 10.00),
            ("DEPL-IDF", "Forfait déplacement zone Île-de-France", "Prise en charge trajet et outillage", "forfait", "u", 55.00, 15.00, 10.00),
            ("REDUC-PRES", "Réducteur de pression à membrane 3/4 réglable", "Protection contre les surpressions réseau", "fourniture", "u", 85.00, 42.00, 10.00)
        ]
        for ref, title, desc, cat, unit, price, cost, vat in demo_items:
            conn.execute(text("""
                INSERT INTO catalog_items (tenant_id, reference, title, description, category, unit, unit_price_ht, cost_ht, vat_rate)
                VALUES (:tenant_id, :reference, :title, :description, :category, :unit, :price, :cost, :vat)
            """), {
                "tenant_id": TENANT_ID,
                "reference": ref,
                "title": title,
                "description": desc,
                "category": cat,
                "unit": unit,
                "price": price,
                "cost": cost,
                "vat": vat
            })

print("✓ Base Supabase prête : profil entreprise et catalogue initialisés avec succès.")
