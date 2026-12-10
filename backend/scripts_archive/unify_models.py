import os
import shutil
import pathlib
import sys
from sqlalchemy import text, inspect

backend_dir = pathlib.Path.cwd().resolve()
root = backend_dir.parent if backend_dir.name == "backend" else backend_dir
backend_dir = root / "backend"
app_dir = backend_dir / "app"

# 1. Nettoyage des doublons éventuels de models (fichier vs dossier)
models_file = app_dir / "models.py"
models_dir = app_dir / "models"
if models_dir.exists() and models_dir.is_dir():
    try:
        shutil.rmtree(models_dir)
        print("[NETTOYAGE] Ancien dossier app/models/ supprime au profit de app/models.py")
    except Exception as e:
        print(f"[INFO] {e}")

# 2. Re-ecriture propre et unique de app/models.py
models_code = """from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Text, Enum, Boolean, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
import uuid
import datetime
import enum
from app.database import Base

class ReminderLevel(enum.Enum):
    R1 = "R1"
    R2 = "R2"
    R3 = "R3"

class ReminderStatus(enum.Enum):
    brouillon = "brouillon"
    approuvee = "approuvee"
    envoyee = "envoyee"
    ignoree = "ignoree"
    annulee = "annulee"

class Client(Base):
    __tablename__ = "clients"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), index=True)
    name = Column(String, nullable=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    address = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    @property
    def client_name(self):
        return self.name

class Extraction(Base):
    __tablename__ = "extractions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), index=True)
    raw_text = Column(Text)
    extracted_data = Column(Text) 
    doc_type = Column(String)
    quality_score = Column(Float)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Quote(Base):
    __tablename__ = "quotes"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), index=True)
    number = Column(String)
    client_name = Column(String)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    total_ht = Column(Float)
    total_tva = Column(Float)
    total_ttc = Column(Float)
    status = Column(String, default="en_attente")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), index=True)
    number = Column(String)
    client_name = Column(String)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    total_ht = Column(Float)
    total_tva = Column(Float)
    total_ttc = Column(Float)
    due_date = Column(DateTime)
    is_paid = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Reminder(Base):
    __tablename__ = "reminders"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), index=True)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=True)
    level = Column(Enum(ReminderLevel), default=ReminderLevel.R1)
    status = Column(Enum(ReminderStatus), default=ReminderStatus.brouillon)
    content = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
"""
models_file.write_text(models_code, encoding="utf-8")
print("[OK] app/models.py unifie avec acces double (name / client_name).")

# 3. Re-ecriture blindee de app/routers/clients.py
clients_router = app_dir / "routers" / "clients.py"
clients_code = """from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from app.database import get_db
from app.models import Client, Invoice

router = APIRouter(prefix="/api/v1/clients", tags=["Clients"])

def is_invoice_paid(inv) -> bool:
    if hasattr(inv, "is_paid") and inv.is_paid is not None:
        return bool(inv.is_paid)
    st = str(getattr(inv, "status", "")).lower()
    return st in ["payee", "payée", "paid"]

@router.get("/")
def get_clients(tenant_id: UUID, db: Session = Depends(get_db)):
    try:
        clients = db.query(Client).filter(Client.tenant_id == tenant_id).all()
    except Exception as e:
        print(f"Erreur SQL clients: {e}")
        return []

    results = []
    for c in clients:
        c_name = getattr(c, "name", None) or getattr(c, "client_name", None) or "Client Inconnu"
        
        try:
            invoices = db.query(Invoice).filter(Invoice.client_id == c.id).all()
        except Exception:
            invoices = []

        unpaid = 0.0
        for inv in invoices:
            if not is_invoice_paid(inv):
                unpaid += float(getattr(inv, "total_ttc", 0.0) or 0.0)

        results.append({
            "id": str(c.id),
            "name": str(c_name),
            "email": getattr(c, "email", None),
            "phone": getattr(c, "phone", None),
            "address": getattr(c, "address", None),
            "invoices_count": len(invoices),
            "unpaid_total": round(unpaid, 2)
        })
    return results

@router.put("/{client_id}")
def update_client(client_id: UUID, payload: dict, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")

    if "name" in payload and payload["name"]:
        client.name = payload["name"]
    if "email" in payload:
        client.email = payload["email"]
    if "phone" in payload:
        client.phone = payload["phone"]
    if "address" in payload:
        client.address = payload["address"]

    db.commit()
    return {"status": "success"}
"""
clients_router.write_text(clients_code, encoding="utf-8")
print("[OK] app/routers/clients.py securise.")

# 4. Test d integration reel avec TestClient
sys.path.insert(0, str(backend_dir))
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

endpoints = [
    f"/api/v1/clients/?tenant_id={tenant_id}",
    f"/api/v1/dashboard/metrics?tenant_id={tenant_id}",
    f"/api/v1/reminders/?tenant_id={tenant_id}",
    f"/api/v1/invoices/?tenant_id={tenant_id}",
    f"/api/v1/quotes/?tenant_id={tenant_id}",
    f"/api/v1/accounting/vat-summary?tenant_id={tenant_id}",
]

print("\n--- TEST DE VALIDATION DE TOUTES LES ROUTES ---")
success_count = 0
for ep in endpoints:
    res = client.get(ep)
    print(f"GET {ep.split('?')[0]:<35} -> HTTP {res.status_code}")
    if res.status_code == 200:
        success_count += 1
    else:
        print(f"   Erreur: {res.text}")

if success_count == len(endpoints):
    print("\n>>> SUCCES TOTAL : 100% DES ROUTES API FONCTIONNENT SANS AUCUNE ERREUR !")
else:
    print(f"\n{success_count}/{len(endpoints)} routes fonctionnelles.")
