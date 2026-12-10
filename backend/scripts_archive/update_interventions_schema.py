from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    print("Mise a niveau de la table interventions...")
    conn.execute(text("""
        ALTER TABLE interventions 
        ADD COLUMN IF NOT EXISTS quote_id UUID REFERENCES quotes(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS invoice_id UUID REFERENCES invoices(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS before_photos JSONB DEFAULT '[]'::jsonb,
        ADD COLUMN IF NOT EXISTS after_photos JSONB DEFAULT '[]'::jsonb,
        ADD COLUMN IF NOT EXISTS signature_data TEXT,
        ADD COLUMN IF NOT EXISTS signer_name VARCHAR(255),
        ADD COLUMN IF NOT EXISTS signed_at TIMESTAMP WITH TIME ZONE,
        ADD COLUMN IF NOT EXISTS completed_at TIMESTAMP WITH TIME ZONE;
    """))
    conn.commit()
    print("Table interventions mise a niveau avec succes !")
