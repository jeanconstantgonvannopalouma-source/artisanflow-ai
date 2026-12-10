import os
from sqlalchemy import create_engine, text

db_url = None
if os.path.exists(".env"):
    with open(".env", "r") as f:
        for line in f:
            if line.startswith("DATABASE_URL="):
                db_url = line.split("=")[1].strip().strip('"')

if not db_url:
    print("❌ Erreur : DATABASE_URL non trouvée.")
    exit(1)

# Forcer pg8000 si ce n'est pas spécifié
if "postgresql://" in db_url and "pg8000" not in db_url:
    db_url = db_url.replace("postgresql://", "postgresql+pg8000://")

try:
    engine = create_engine(db_url)
    with engine.connect() as conn:
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS clients (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            address TEXT,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(tenant_id, name)
        );
        """))
        conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS client_id UUID;"))
        conn.execute(text("ALTER TABLE quotes ADD COLUMN IF NOT EXISTS client_id UUID;"))
        conn.commit()
        print("✅ Base de données mise à jour avec succès !")
except Exception as e:
    print(f"❌ Erreur : {e}")
