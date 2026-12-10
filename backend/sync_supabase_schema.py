# backend/sync_supabase_schema.py
import sys
from sqlalchemy import text
from app.database import engine

def inspect_and_sync():
    print("=" * 60)
    print("SYNCHRONISATION ET HARMONISATION SCHEMA SUPABASE")
    print("=" * 60)
    
    with engine.connect() as conn:
        print("\n1. Harmonisation de la table 'clients'...")
        conn.execute(text("""
            ALTER TABLE clients ADD COLUMN IF NOT EXISTS name VARCHAR(255);
            ALTER TABLE clients ADD COLUMN IF NOT EXISTS client_name VARCHAR(255);
            
            UPDATE clients 
            SET name = COALESCE(company_name, CONCAT(first_name, ' ', last_name), 'Client sans nom')
            WHERE name IS NULL;
            
            UPDATE clients 
            SET client_name = name 
            WHERE client_name IS NULL;
        """))

        print("\n2. Harmonisation de la table 'invoices'...")
        conn.execute(text("""
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS number VARCHAR(50);
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS is_paid BOOLEAN DEFAULT FALSE;
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS client_name VARCHAR(255);
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS total_ht NUMERIC(10, 2);
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS total_tva NUMERIC(10, 2);
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS total_ttc NUMERIC(10, 2);
            
            UPDATE invoices 
            SET number = invoice_number 
            WHERE number IS NULL AND invoice_number IS NOT NULL;
            
            UPDATE invoices 
            SET is_paid = (LOWER(status::text) IN ('payee', 'payée', 'paid'))
            WHERE is_paid IS NULL;
            
            UPDATE invoices 
            SET total_ht = (amount_ht_cents / 100.0) 
            WHERE total_ht IS NULL AND amount_ht_cents IS NOT NULL;
            
            UPDATE invoices 
            SET total_tva = (vat_amount_cents / 100.0) 
            WHERE total_tva IS NULL AND vat_amount_cents IS NOT NULL;
            
            UPDATE invoices 
            SET total_ttc = (amount_ttc_cents / 100.0) 
            WHERE total_ttc IS NULL AND amount_ttc_cents IS NOT NULL;

            UPDATE invoices i
            SET client_name = COALESCE(c.name, c.company_name, 'Client inconnu')
            FROM clients c
            WHERE i.client_id = c.id AND (i.client_name IS NULL OR i.client_name = '');
        """))

        print("\n3. Harmonisation de la table 'quotes'...")
        conn.execute(text("""
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS number VARCHAR(50);
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS client_name VARCHAR(255);
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_ht NUMERIC(10, 2);
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_tva NUMERIC(10, 2);
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_ttc NUMERIC(10, 2);
            
            UPDATE quotes 
            SET number = quote_number 
            WHERE number IS NULL AND quote_number IS NOT NULL;
            
            UPDATE quotes 
            SET total_ht = (amount_ht_cents / 100.0) 
            WHERE total_ht IS NULL AND amount_ht_cents IS NOT NULL;
            
            UPDATE quotes 
            SET total_tva = (vat_amount_cents / 100.0) 
            WHERE total_tva IS NULL AND vat_amount_cents IS NOT NULL;
            
            UPDATE quotes 
            SET total_ttc = (amount_ttc_cents / 100.0) 
            WHERE total_ttc IS NULL AND amount_ttc_cents IS NOT NULL;

            UPDATE quotes q
            SET client_name = COALESCE(c.name, c.company_name, 'Client inconnu')
            FROM clients c
            WHERE q.client_id = c.id AND (q.client_name IS NULL OR q.client_name = '');
        """))

        print("\n4. Harmonisation de la table 'reminders'...")
        conn.execute(text("""
            ALTER TABLE reminders ADD COLUMN IF NOT EXISTS content TEXT;
            ALTER TABLE reminders ADD COLUMN IF NOT EXISTS message TEXT;
            
            UPDATE reminders 
            SET content = COALESCE(body, message, subject, 'Relance automatique')
            WHERE content IS NULL;
            
            UPDATE reminders 
            SET message = content 
            WHERE message IS NULL;
        """))

        conn.commit()
        print("\n" + "=" * 60)
        print("[SUCCES] Schema PostgreSQL Supabase 100% harmonise et pret !")
        print("=" * 60)

if __name__ == "__main__":
    inspect_and_sync()