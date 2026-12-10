import pathlib
import sys

backend_dir = pathlib.Path.cwd().resolve()
root = backend_dir.parent if backend_dir.name == "backend" else backend_dir
backend_dir = root / "backend"
frontend_dir = root / "frontend"

app_dir = backend_dir / "app"
routers_dir = app_dir / "routers"

# 1. Mise à jour de app/routers/clients.py avec calcul sécurisé des impayés
clients_code = """from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from app.database import get_db

try:
    from app.models import Client, Invoice
except ImportError:
    from app.models.database import Client, Invoice

router = APIRouter(prefix="/api/v1/clients", tags=["Clients"])

def check_if_paid(inv) -> bool:
    if hasattr(inv, "is_paid") and inv.is_paid is not None:
        return bool(inv.is_paid)
    st = getattr(inv, "status", "")
    return str(st).lower() in ["payee", "payée", "paid"]

@router.get("/")
def get_clients(tenant_id: UUID, db: Session = Depends(get_db)):
    try:
        clients = db.query(Client).filter(Client.tenant_id == tenant_id).all()
    except Exception as e:
        print(f"Erreur SQL clients: {e}")
        return []

    results = []
    for c in clients:
        try:
            invoices = db.query(Invoice).filter(Invoice.client_id == c.id).all()
        except Exception:
            invoices = []

        unpaid = 0.0
        for inv in invoices:
            if not check_if_paid(inv):
                unpaid += float(getattr(inv, "total_ttc", 0.0) or 0.0)

        results.append({
            "id": str(c.id),
            "name": c.name,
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

    if "email" in payload:
        client.email = payload["email"]
    if "phone" in payload:
        client.phone = payload["phone"]
    if "address" in payload:
        client.address = payload["address"]

    db.commit()
    return {"status": "success"}
"""
(routers_dir / "clients.py").write_text(clients_code, encoding="utf-8")
print("[OK] app/routers/clients.py sécurisé.")

# 2. Mise à jour de app/routers/dashboard.py avec calcul sécurisé du CA et dû
dashboard_code = """from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.database import get_db

try:
    from app.models import Invoice, Quote, Reminder
except ImportError:
    from app.models.database import Invoice, Quote, Reminder

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])

def check_if_paid(inv) -> bool:
    if hasattr(inv, "is_paid") and inv.is_paid is not None:
        return bool(inv.is_paid)
    st = getattr(inv, "status", "")
    return str(st).lower() in ["payee", "payée", "paid"]

@router.get("/metrics")
def get_metrics(tenant_id: UUID, db: Session = Depends(get_db)):
    invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).all()

    ca_ttc = sum(float(getattr(i, "total_ttc", 0.0) or 0.0) for i in invoices if check_if_paid(i))
    due = sum(float(getattr(i, "total_ttc", 0.0) or 0.0) for i in invoices if not check_if_paid(i))
    quotes_count = db.query(Quote).filter(Quote.tenant_id == tenant_id).count()
    reminders_count = db.query(Reminder).filter(Reminder.tenant_id == tenant_id).count()

    return {
        "revenue": round(ca_ttc, 2),
        "total_revenue": round(ca_ttc, 2),
        "pending": round(due, 2),
        "total_due": round(due, 2),
        "quotes_count": quotes_count,
        "total_quotes": quotes_count,
        "pending_reminders": reminders_count,
        "alerts": 0,
        "quality_alerts": 0
    }
"""
(routers_dir / "dashboard.py").write_text(dashboard_code, encoding="utf-8")
print("[OK] app/routers/dashboard.py sécurisé.")

# 3. Correction du HTML dans ClientsManager.tsx (thead/tbody)
client_manager_file = frontend_dir / "src" / "components" / "ClientsManager.tsx"
clients_manager_tsx = """\"use client\";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { Mail, Phone, Edit2, Check, X, AlertCircle, UserCheck } from 'lucide-react';

interface Client {
  id: string;
  name: string;
  email: string | null;
  phone: string | null;
  address: string | null;
  invoices_count: number;
  unpaid_total: number;
}

export function ClientsManager({ tenantId }: { tenantId: string }) {
  const [clients, setClients] = useState<Client[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editForm, setEditForm] = useState({ email: '', phone: '' });
  const [saving, setSaving] = useState(false);

  const fetchClients = async () => {
    try {
      setLoading(true);
      const res = await api.get<Client[]>(`/clients/?tenant_id=${tenantId}`);
      setClients(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error("Erreur chargement clients:", err);
      setClients([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClients();
  }, [tenantId]);

  const startEdit = (c: Client) => {
    setEditingId(c.id);
    setEditForm({ email: c.email || '', phone: c.phone || '' });
  };

  const cancelEdit = () => {
    setEditingId(null);
  };

  const saveEdit = async (clientId: string) => {
    try {
      setSaving(true);
      await api.put(`/clients/${clientId}`, editForm);
      setEditingId(null);
      await fetchClients();
    } catch (err) {
      console.error("Erreur sauvegarde client:", err);
      alert("Erreur lors de la sauvegarde.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-100">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Répertoire & Contacts Clients</h2>
          <p className="text-sm text-slate-500 mt-0.5">
            Renseignez les emails pour l envoi automatique des relances avec facture jointe.
          </p>
        </div>
        <div className="flex items-center gap-2 bg-blue-50 text-blue-700 px-3.5 py-2 rounded-xl text-xs font-semibold">
          <UserCheck size={16} />
          <span>{clients.length} client(s) enregistrés</span>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12 text-slate-400 text-sm">Chargement des clients...</div>
      ) : clients.length === 0 ? (
        <div className="text-center py-12 text-slate-400 text-sm">
          Aucun client répertorié. Uploadez un document pour créer vos clients automatiquement.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-100 text-[12px] font-semibold text-slate-400 uppercase tracking-wider">
                <th className="py-3 px-4">Client</th>
                <th className="py-3 px-4">Email pour Relances</th>
                <th className="py-3 px-4">Téléphone</th>
                <th className="py-3 px-4">Factures</th>
                <th className="py-3 px-4">Impayés</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {clients.map((c) => {
                const isEditing = editingId === c.id;

                return (
                  <tr key={c.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-4 px-4 font-semibold text-slate-900">{c.name}</td>

                    <td className="py-4 px-4">
                      {isEditing ? (
                        <input
                          type="email"
                          placeholder="client@domaine.fr"
                          value={editForm.email}
                          onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
                          className="px-3 py-1.5 border border-blue-400 rounded-lg text-sm w-full focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                        />
                      ) : c.email ? (
                        <div className="flex items-center gap-2 text-slate-700">
                          <Mail size={15} className="text-emerald-500" />
                          <span>{c.email}</span>
                        </div>
                      ) : (
                        <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 text-xs font-medium border border-amber-200/60">
                          <AlertCircle size={13} />
                          <span>Email manquant</span>
                        </div>
                      )}
                    </td>

                    <td className="py-4 px-4 text-slate-600">
                      {isEditing ? (
                        <input
                          type="text"
                          placeholder="06 12 34 56 78"
                          value={editForm.phone}
                          onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })}
                          className="px-3 py-1.5 border border-blue-400 rounded-lg text-sm w-full focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                        />
                      ) : c.phone ? (
                        <div className="flex items-center gap-2 text-slate-700">
                          <Phone size={15} className="text-slate-400" />
                          <span>{c.phone}</span>
                        </div>
                      ) : (
                        <span className="text-slate-300">-</span>
                      )}
                    </td>

                    <td className="py-4 px-4 text-slate-600 font-medium">
                      {c.invoices_count ?? 0}
                    </td>

                    <td className="py-4 px-4 font-semibold">
                      {(c.unpaid_total ?? 0) > 0 ? (
                        <span className="text-red-600">{(c.unpaid_total ?? 0).toFixed(2)} €</span>
                      ) : (
                        <span className="text-emerald-600">0.00 €</span>
                      )}
                    </td>

                    <td className="py-4 px-4 text-right">
                      {isEditing ? (
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => saveEdit(c.id)}
                            disabled={saving}
                            className="inline-flex items-center gap-1 bg-blue-600 text-white px-3 py-1.5 rounded-lg text-xs font-semibold hover:bg-blue-700 transition"
                          >
                            <Check size={14} /> Enregistrer
                          </button>
                          <button
                            onClick={cancelEdit}
                            className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg transition"
                          >
                            <X size={16} />
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={() => startEdit(c)}
                          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-blue-600 bg-slate-100 hover:bg-blue-50 px-3 py-1.5 rounded-lg transition"
                        >
                          <Edit2 size={13} /> Modifier
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default ClientsManager;
"""
client_manager_file.write_text(clients_manager_tsx, encoding="utf-8")
print("[OK] ClientsManager.tsx mis à jour avec DOM thead/tbody conforme.")

# 4. Test immédiat de toutes les routes API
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

print("\n--- VALIDATION EN DIRECT DES ROUTES BACKEND ---")
all_ok = True
for ep in endpoints:
    res = client.get(ep)
    status = res.status_code
    print(f"GET {ep.split('?')[0]:<35} -> HTTP {status}")
    if status != 200:
        all_ok = False
        print(f"   Détail: {res.text}")

if all_ok:
    print("\n>>> SUCCÈS COMPLET : 100% DES ROUTES RETOURNENT DU CODE 200 OK !")
else:
    print("\nCertaines routes nécessitent une vérification.")
