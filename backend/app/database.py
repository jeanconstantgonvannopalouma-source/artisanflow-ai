import os
import urllib.parse
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# 1. Chargement du .env
backend_env = Path(__file__).resolve().parent.parent / ".env"
root_env = Path(__file__).resolve().parent.parent.parent / ".env"
if backend_env.exists():
    load_dotenv(dotenv_path=backend_env, encoding="utf-8-sig")
elif root_env.exists():
    load_dotenv(dotenv_path=root_env, encoding="utf-8-sig")
else:
    load_dotenv(encoding="utf-8-sig")

DATABASE_URL = (
    os.getenv("DATABASE_URL")
    or os.getenv("POSTGRES_URL")
    or os.getenv("SUPABASE_DATABASE_URL")
)

if not DATABASE_URL:
    raise ValueError(f"DATABASE_URL introuvable dans {backend_env}")

# 2. Utilisation systématique du driver pg8000 (Pure Python, sans DLL native)
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+pg8000://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+pg8000" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+pg8000://", 1)

# 3. Nettoyage du paramètre pgbouncer
if "?" in DATABASE_URL:
    url_parts = urllib.parse.urlsplit(DATABASE_URL)
    query_dict = urllib.parse.parse_qs(url_parts.query)
    query_dict.pop("pgbouncer", None)
    new_query = urllib.parse.urlencode(query_dict, doseq=True)
    DATABASE_URL = urllib.parse.urlunsplit((
        url_parts.scheme,
        url_parts.netloc,
        url_parts.path,
        new_query,
        url_parts.fragment
    ))

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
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

# 4. Fonction de récupération de tenant_id (fallback pour import résilient)
# Cette fonction est importable depuis app.database en dernier recours.
# La source originale est app.core.auth.get_current_tenant_id
def get_current_tenant_id(
    authorization: Optional[str] = None,
    tenant_id_query: Optional[str] = None,
    db: Optional[Session] = None
) -> str:
    """
    Fallback get_current_tenant_id pour import résilient depuis app.database.
    La source originale est app.core.auth.get_current_tenant_id.
    En mode démo/développement, retourne le tenant par défaut.
    """
    import os
    from fastapi import HTTPException, status
    from sqlalchemy.orm import Session
    from sqlalchemy import text
    
    default_tenant = os.getenv("DEFAULT_TENANT_ID", "1f6bab05-2753-49da-a452-1c4ee6ea9a88")
    
    # En mode démo, retourner le tenant par défaut
    if not authorization and not tenant_id_query and not db:
        return default_tenant
    
    # Sinon, lever une erreur orientée développement
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Identifiant de tenant requis - configurer l'authentification",
        headers={"WWW-Authenticate": "Bearer"},
    )
