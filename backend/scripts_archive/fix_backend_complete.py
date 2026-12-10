import os
import sys
import pathlib
import traceback

# 1. Détection des chemins
backend_dir = pathlib.Path.cwd()
if backend_dir.name != "backend" and (backend_dir / "backend").exists():
    backend_dir = backend_dir / "backend"

app_dir = backend_dir / "app"
app_dir.mkdir(parents=True, exist_ok=True)
(app_dir / "routers").mkdir(parents=True, exist_ok=True)
(app_dir / "services").mkdir(parents=True, exist_ok=True)

# 2. Création des __init__.py indispensables
(app_dir / "__init__.py").touch(exist_ok=True)
(app_dir / "routers" / "__init__.py").touch(exist_ok=True)
(app_dir / "services" / "__init__.py").touch(exist_ok=True)

# 3. Création de app/database.py
database_code = """import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Recherche du fichier .env
env_paths = [
    Path.cwd() / ".env",
    Path.cwd().parent / ".env",
    Path(__file__).resolve().parent.parent / ".env"
]
for p in env_paths:
    if p.exists():
        load_dotenv(dotenv_path=p)
        break

DATABASE_URL = os.getenv("DATABASE_URL", "")

if DATABASE_URL.startswith("postgresql://") and "pg8000" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+pg8000://", 1)

if not DATABASE_URL:
    DATABASE_URL = "sqlite:///./artisanflow.db"

connect_args = {}
if "sqlite" in DATABASE_URL:
    connect_args = {"check_same_thread": False}

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args=connect_args
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
"""
(app_dir / "database.py").write_text(database_code, encoding="utf-8")
print("[OK] app/database.py configure.")

# 4. Alias app/db.py (double securite)
db_alias_code = """from app.database import engine, SessionLocal, Base, get_db"""
(app_dir / "db.py").write_text(db_alias_code, encoding="utf-8")
print("[OK] app/db.py alias configure.")

# 5. Mise a jour app/routers/clients.py
clients_code = """from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel

from app.database import get_db
from app.models import Client, Invoice

router = APIRouter(prefix="/api/v1/clients", tags=["Clients"])

class ClientUpdateSchema(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None

class ClientOutSchema(BaseModel):
    id: UUID
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    invoices_count: int = 0
    unpaid_total: float = 0.0

    class Config:
        from_attributes = True

@router.get("/", response_model=List[ClientOutSchema])
def get_clients(tenant_id: UUID, db: Session = Depends(get_db)):
    clients = db.query(Client).filter(Client.tenant_id == tenant_id).all()
    result = []
    for c in clients:
        invoices = db.query(Invoice).filter(Invoice.client_id == c.id).all()
        unpaid = sum(inv.total_ttc for inv in invoices if not inv.is_paid)
        result.append(ClientOutSchema(
            id=c.id,
            name=c.name,
            email=c.email,
            phone=c.phone,
            address=c.address,
            invoices_count=len(invoices),
            unpaid_total=round(unpaid, 2)
        ))
    return result

@router.put("/{client_id}")
def update_client(client_id: UUID, payload: ClientUpdateSchema, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")
    
    if payload.name is not None:
        client.name = payload.name
    if payload.email is not None:
        client.email = payload.email
    if payload.phone is not None:
        client.phone = payload.phone
    if payload.address is not None:
        client.address = payload.address

    db.commit()
    db.refresh(client)
    return client
"""
(app_dir / "routers" / "clients.py").write_text(clients_code, encoding="utf-8")
print("[OK] app/routers/clients.py configure.")

# 6. Test d'import immediat
sys.path.insert(0, str(backend_dir))
try:
    from app.main import app
    print("\n========================================================")
    print("SUCCESS: L'application FastAPI demarre sans AUCUNE erreur !")
    print("========================================================")
except Exception as e:
    print("\nERREUR LORS DU TEST D IMPORTATION :")
    traceback.print_exc()
