from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    print("Mise a niveau de la table expenses...")
    conn.execute(text("""
        ALTER TABLE expenses 
        ADD COLUMN IF NOT EXISTS quote_id UUID REFERENCES quotes(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS intervention_id UUID REFERENCES interventions(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS category VARCHAR(100) DEFAULT 'Matériaux',
        ADD COLUMN IF NOT EXISTS invoice_date DATE DEFAULT CURRENT_DATE,
        ADD COLUMN IF NOT EXISTS vat_rate NUMERIC(5,2) DEFAULT 20.0,
        ADD COLUMN IF NOT EXISTS total_ht NUMERIC(10,2),
        ADD COLUMN IF NOT EXISTS total_ttc NUMERIC(10,2),
        ADD COLUMN IF NOT EXISTS items_detail JSONB DEFAULT '[]'::jsonb,
        ADD COLUMN IF NOT EXISTS receipt_url TEXT;
    """))
    conn.commit()
    print("Table expenses enrichie avec succes !")
