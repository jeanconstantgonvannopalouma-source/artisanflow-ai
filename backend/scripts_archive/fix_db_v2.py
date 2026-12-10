import sys
import os
# Force l'ajout du dossier actuel au chemin de recherche de Python
sys.path.append(os.getcwd())

try:
    from sqlalchemy import text
    from app.database import engine
    
    with engine.connect() as conn:
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS clients (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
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
        print("✅ Base de données mise à jour avec succès (Table Clients + Liens) !")
except Exception as e:
    print(f"❌ Erreur : {e}")
