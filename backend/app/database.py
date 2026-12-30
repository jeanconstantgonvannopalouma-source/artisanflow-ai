import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Récupération de l'URL Supabase
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
)

# Correction automatique du dialecte pour éviter l'erreur "No module named psycopg"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+pg8000://", 1)
elif DATABASE_URL.startswith("postgresql://") and not DATABASE_URL.startswith("postgresql+"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+pg8000://", 1)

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