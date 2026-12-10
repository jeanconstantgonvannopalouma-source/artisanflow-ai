import pathlib

# Détection de la racine du projet
cwd = pathlib.Path.cwd().resolve()
root = cwd.parent if cwd.name in ["backend", "frontend"] else cwd

# 1. CORRECTION BACKEND : clients.py avec import relatif et sécurisé
clients_py = root / "backend" / "app" / "routers" / "clients.py"
clients_py_code = """from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel

try:
    from ..database import get_db
    from ..models import Client, Invoice
except (ImportError, ValueError):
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
clients_py.parent.mkdir(parents=True, exist_ok=True)
clients_py.write_text(clients_py_code, encoding="utf-8")
print("[OK] Backend clients.py corrige avec succes.")

# 2. CORRECTION FRONTEND : Ajouter export default a tous les composants qui en ont besoin
components_dir = root / "frontend" / "src" / "components"
for tsx_file in components_dir.glob("*.tsx"):
    content = tsx_file.read_text(encoding="utf-8")
    comp_name = tsx_file.stem
    if "export default" not in content:
        tsx_file.write_text(content + f"\n\nexport default {comp_name};\n", encoding="utf-8")
        print(f"[OK] Export default ajoute a {tsx_file.name}")

# 3. MISE A JOUR page.tsx
page_tsx = root / "frontend" / "src" / "app" / "page.tsx"
page_code = """\"use client\";

import React, { useState } from 'react';
import Header from '@/components/Header';
import MetricCards from '@/components/MetricCards';
import VatSummaryCard from '@/components/VatSummaryCard';
import UploadZone from '@/components/UploadZone';
import QuotesTable from '@/components/QuotesTable';
import InvoicesTable from '@/components/InvoicesTable';
import RemindersQueue from '@/components/RemindersQueue';
import ClientsManager from '@/components/ClientsManager';
import { LayoutDashboard, Users } from 'lucide-react';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function Home() {
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [activeTab, setActiveTab] = useState<'dashboard' | 'clients'>('dashboard');

  const handleRefresh = () => {
    setRefreshTrigger((prev) => prev + 1);
  };

  return (
    <div className="min-h-screen bg-slate-50/50 flex flex-col font-sans">
      <Header tenantId={TENANT_ID} />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        <div className="flex border-b border-slate-200 space-x-6">
          <button
            onClick={() => setActiveTab('dashboard')}
            className={`flex items-center gap-2 pb-3 px-1 font-semibold text-sm border-b-2 transition-all ${
              activeTab === 'dashboard'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <LayoutDashboard size={18} />
            Tableau de bord & Facturation
          </button>

          <button
            onClick={() => setActiveTab('clients')}
            className={`flex items-center gap-2 pb-3 px-1 font-semibold text-sm border-b-2 transition-all ${
              activeTab === 'clients'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Users size={18} />
            Répertoire Clients (CRM)
          </button>
        </div>

        {activeTab === 'dashboard' ? (
          <>
            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 items-start">
              <div className="lg:col-span-3">
                <MetricCards tenantId={TENANT_ID} refreshTrigger={refreshTrigger} />
              </div>
              <div className="lg:col-span-1">
                <VatSummaryCard tenantId={TENANT_ID} refreshTrigger={refreshTrigger} />
              </div>
            </div>

            <UploadZone tenantId={TENANT_ID} onProcessed={handleRefresh} />

            <div className="grid grid-cols-1 gap-8">
              <RemindersQueue tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onUpdated={handleRefresh} />
              <QuotesTable tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onConverted={handleRefresh} />
              <InvoicesTable tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onPaid={handleRefresh} />
            </div>
          </>
        ) : (
          <ClientsManager tenantId={TENANT_ID} />
        )}
      </main>
    </div>
  );
}
"""
page_tsx.write_text(page_code, encoding="utf-8")
print("[OK] page.tsx mis a jour.")
print("\n>>> Tout est repare et pret a l emploi !")
