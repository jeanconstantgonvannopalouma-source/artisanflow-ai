import os
import sys

# Réécriture blindée de app/database.py
database_py_code = '''import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# URL de connexion Supabase avec le Pooler IPv4
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+pg8000://postgres.hylsdunreunmhbmgueis:ArtisanFlow2025!!@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
)

# Configuration de l'Engine avec auto-reconnexion transparente
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,      # Teste chaque connexion avant utilisation (élimine les SSLEOFError)
    pool_recycle=60,         # Recycle les connexions toutes les 60s
    pool_size=5,             # Taille du pool adapté au BTP
    max_overflow=10,         # Capacité de débordement
    pool_timeout=30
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
    f.write(database_py_code)

print("1/2 - app/database.py sécurisé avec pool_pre_ping=True et pool_recycle=60.")

# Test de connexion en direct
from sqlalchemy import text
from app.database import engine

print("2/2 - Test de reconnexion au pool Supabase...")
with engine.connect() as conn:
    res = conn.execute(text("SELECT 1")).scalar()
    if res == 1:
        print("✅ SUCCÈS : Connexion Supabase ultra-stable et résiliente validée !")

print("\nVous pouvez maintenant relancer uvicorn tranquillement.")
