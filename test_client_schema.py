import os
from sqlalchemy import create_engine, text

db_url = os.environ.get("DATABASE_URL", "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres")
engine = create_engine(db_url)

with engine.connect() as conn:
    print("--- COLONNES DE LA TABLE CLIENTS ---")
    cols = conn.execute(text("""
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = 'clients'
        ORDER BY ordinal_position;
    """)).mappings().all()
    for c in cols:
        print(f"Col: {c['column_name']} | Type: {c['data_type']} | Nullable: {c['is_nullable']} | Default: {c['column_default']}")

    print("\n--- CONTRAINTES DE LA TABLE CLIENTS ---")
    cons = conn.execute(text("""
        SELECT conname, pg_get_constraintdef(c.oid)
        FROM pg_constraint c
        JOIN pg_namespace n ON n.oid = c.connamespace
        WHERE conrelid = 'clients'::regclass;
    """)).fetchall()
    for name, definition in cons:
        print(f"Contrainte: {name} => {definition}")
