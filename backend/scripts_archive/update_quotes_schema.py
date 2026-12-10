from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    print("Mise a niveau de la table quotes...")
    conn.execute(text("""
        ALTER TABLE quotes 
        ADD COLUMN IF NOT EXISTS signature_data TEXT,
        ADD COLUMN IF NOT EXISTS signer_name VARCHAR(255),
        ADD COLUMN IF NOT EXISTS deposit_invoice_id UUID REFERENCES invoices(id) ON DELETE SET NULL;
    """))
    conn.commit()
    print("Table quotes mise a niveau avec succes !")
