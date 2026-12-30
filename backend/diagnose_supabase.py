import os
import sys
from sqlalchemy import create_engine, text

# Détection automatique du dossier backend
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 1. Vérifier si un fichier .env existe (dans backend/ ou à la racine)
env_paths = [
    os.path.join(BASE_DIR, ".env"),
    os.path.join(BASE_DIR, "..", ".env"),
    os.path.join(BASE_DIR, "app", ".env")
]

env_url = None
for env_path in env_paths:
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith("DATABASE_URL="):
                    env_url = line.strip().split("DATABASE_URL=", 1)[1].strip('"\'')
                    print(f"Trouvé dans {env_path} : {env_url[:40]}...")
                    break
        if env_url:
            break

# Nouvel identifiant de projet Supabase actif (issu de votre dashboard)
PROJECT_REF = "hcfuovhihjmfcmngfldw"
DB_PASS = "ArtisanFlow2025!!"

# Liste des variantes d'URL Supabase à tester
test_urls = []
if env_url:
    test_urls.append(("Depuis .env", env_url))

# 1. Pooler Supabase Transaction / Session (Port 6543) - Régions courantes
test_urls.append((
    "Pooler Supabase (Port 6543 - eu-central-1)",
    f"postgresql+pg8000://postgres.{PROJECT_REF}:{DB_PASS}@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
))
test_urls.append((
    "Pooler Supabase (Port 6543 - eu-west-3 Paris)",
    f"postgresql+pg8000://postgres.{PROJECT_REF}:{DB_PASS}@aws-0-eu-west-3.pooler.supabase.com:6543/postgres"
))

# 2. Pooler Supabase Session (Port 5432)
test_urls.append((
    "Pooler Supabase (Port 5432 - eu-central-1)",
    f"postgresql+pg8000://postgres.{PROJECT_REF}:{DB_PASS}@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"
))

# 3. Connexion Directe Supabase
test_urls.append((
    f"Direct Supabase (db.{PROJECT_REF}.supabase.co)",
    f"postgresql+pg8000://postgres:{DB_PASS}@db.{PROJECT_REF}.supabase.co:5432/postgres"
))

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
    # Chemin absolu vers app/database.py
    target_db_path = os.path.join(BASE_DIR, "app", "database.py")
    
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
    os.makedirs(os.path.dirname(target_db_path), exist_ok=True)
    with open(target_db_path, "w", encoding="utf-8") as f:
        f.write(db_file_content)
    print(f"\n🎉 {target_db_path} a été configuré avec l'URL 100% fonctionnelle !")
else:
    print("\n⚠️ Aucune des routes automatiques n'a répondu. Vérifiez votre mot de passe Supabase ou l'URL de pooler dans les paramètres Supabase (Project Settings > Database).")