import os
import sys

# Vérifier si un fichier .env existe
env_path = ".env"
env_url = None
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("DATABASE_URL="):
                env_url = line.strip().split("DATABASE_URL=", 1)[1].strip('"\'')
                print(f"Trouvé dans .env : {env_url[:40]}...")

# Liste des variantes d'URL Supabase à tester
test_urls = []
if env_url:
    test_urls.append(("Depuis .env", env_url))

# 1. Pooler Session / Transaction
test_urls.append((
    "Pooler Supabase (Port 6543)",
    "postgresql+pg8000://postgres.hylsdunreunmhbmgueis:ArtisanFlow2025!!@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
))

# 2. Pooler Session (Port 5432)
test_urls.append((
    "Pooler Supabase (Port 5432)",
    "postgresql+pg8000://postgres.hylsdunreunmhbmgueis:ArtisanFlow2025!!@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"
))

# 3. Connexion Directe Supabase
test_urls.append((
    "Direct Supabase (db.hylsdunreunmhbmgueis.supabase.co)",
    "postgresql+pg8000://postgres:ArtisanFlow2025!!@db.hylsdunreunmhbmgueis.supabase.co:5432/postgres"
))

from sqlalchemy import create_engine, text

valid_url = None

print("\n--- Test des différentes routes de connexion à Supabase ---")
for name, url in test_urls:
    print(f"\nTest de : {name}...")
    try:
        eng = create_engine(url, connect_args={"timeout": 10})
        with eng.connect() as conn:
            res = conn.execute(text("SELECT 1")).scalar()
            if res == 1:
                print(f"✅ SUCCÈS ! Connexion établie avec succès via : {name}")
                valid_url = url
                break
    except Exception as e:
        print(f"❌ Échec ({name}) : {e}")

if valid_url:
    # Réécriture propre de app/database.py avec l'URL validée
    db_file_content = f'''import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "{valid_url}")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300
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
        f.write(db_file_content)
    print("\n🎉 app/database.py a été configuré avec l'URL 100% fonctionnelle !")
else:
    print("\n⚠️ Aucune des routes automatiques n'a répondu. Vérifiez si votre projet Supabase n'est pas en pause dans votre console Supabase.")
