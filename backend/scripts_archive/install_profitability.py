import os
import sqlalchemy
from sqlalchemy import text

# 1. Migration Base de Données Supabase (Table expenses)
try:
    from app.database import engine
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS expenses (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                tenant_id UUID NOT NULL,
                client_id UUID,
                supplier_name VARCHAR(100) NOT NULL,
                description VARCHAR(255),
                amount_ht_cents INTEGER NOT NULL DEFAULT 0,
                amount_ttc_cents INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """))
        print("OK: Table 'expenses' prete dans Supabase.")
except Exception as e:
    print(f"Info migration DB: {e}")

# 2. Creation du Router backend/app/routers/profitability.py
router_path = os.path.join("app", "routers", "profitability.py")
router_content = """
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from pydantic import BaseModel
from app.database import get_db

router = APIRouter(prefix="/profitability", tags=["profitability"])

class ExpenseCreate(BaseModel):
    tenant_id: str
    client_id: Optional[str] = None
    supplier_name: str
    description: Optional[str] = ""
    amount_ht: float

@router.get("/")
def get_profitability(tenant_id: str, db: Session = Depends(get_db)):
    # 1. Factures / CA HT par client
    invoices_sql = text('''
        SELECT 
            c.id as client_id,
            COALESCE(c.client_name, c.name, 'Client Divers') as client_name,
            COALESCE(SUM(i.total_ht), 0) as total_ca_ht
        FROM clients c
        LEFT JOIN invoices i ON i.client_id = c.id AND i.tenant_id = :tenant_id
        WHERE c.tenant_id = :tenant_id
        GROUP BY c.id, c.client_name, c.name
    ''')
    clients_ca = db.execute(invoices_sql, {"tenant_id": tenant_id}).mappings().all()

    # 2. Depenses par client
    expenses_sql = text('''
        SELECT 
            COALESCE(client_id::text, 'other') as client_id,
            COALESCE(SUM(amount_ht_cents) / 100.0, 0) as total_expenses_ht
        FROM expenses
        WHERE tenant_id = :tenant_id
        GROUP BY client_id
    ''')
    expenses_data = {row["client_id"]: float(row["total_expenses_ht"]) for row in db.execute(expenses_sql, {"tenant_id": tenant_id}).mappings().all()}

    # 3. Calculer les marges par chantier
    projects = []
    total_revenue_ht = 0.0
    total_expenses_ht = sum(expenses_data.values())

    for row in clients_ca:
        cid = str(row["client_id"])
        ca = float(row["total_ca_ht"])
        cost = expenses_data.get(cid, 0.0)
        margin = ca - cost
        margin_rate = (margin / ca * 100.0) if ca > 0 else 0.0
        
        total_revenue_ht += ca
        projects.append({
            "client_id": cid,
            "client_name": row["client_name"],
            "revenue_ht": round(ca, 2),
            "expenses_ht": round(cost, 2),
            "margin_ht": round(margin, 2),
            "margin_rate": round(margin_rate, 1)
        })

    # Trier par CA decroissant
    projects.sort(key=lambda p: p["revenue_ht"], reverse=True)

    global_margin = total_revenue_ht - total_expenses_ht
    global_margin_rate = (global_margin / total_revenue_ht * 100.0) if total_revenue_ht > 0 else 0.0

    return {
        "total_revenue_ht": round(total_revenue_ht, 2),
        "total_expenses_ht": round(total_expenses_ht, 2),
        "global_margin_ht": round(global_margin, 2),
        "global_margin_rate": round(global_margin_rate, 1),
        "projects": projects
    }

@router.post("/expense")
def add_expense(payload: ExpenseCreate, db: Session = Depends(get_db)):
    amount_cents = int(payload.amount_ht * 100)
    sql = text('''
        INSERT INTO expenses (tenant_id, client_id, supplier_name, description, amount_ht_cents, amount_ttc_cents)
        VALUES (:tenant_id, :client_id, :supplier_name, :description, :amount_ht_cents, :amount_ttc_cents)
        RETURNING id
    ''')
    res = db.execute(sql, {
        "tenant_id": payload.tenant_id,
        "client_id": payload.client_id if payload.client_id else None,
        "supplier_name": payload.supplier_name,
        "description": payload.description,
        "amount_ht_cents": amount_cents,
        "amount_ttc_cents": int(amount_cents * 1.20)
    }).fetchone()
    db.commit()
    return {"status": "success", "id": str(res[0])}
"""

with open(router_path, "w", encoding="utf-8") as f:
    f.write(router_content.strip())
print(f"OK: Router cree : {router_path}")

# 3. Enregistrement du router dans app/main.py
main_path = os.path.join("app", "main.py")
if os.path.exists(main_path):
    with open(main_path, "r", encoding="utf-8") as f:
        main_code = f.read()
    if "profitability.router" not in main_code:
        main_code = "from app.routers import profitability\n" + main_code
        main_code = main_code.replace("app.include_router(accounting.router", "app.include_router(profitability.router, prefix=\"/api/v1\")\napp.include_router(accounting.router")
        with open(main_path, "w", encoding="utf-8") as f:
            f.write(main_code)
        print("OK: Router profitability enregistre dans main.py")

# 4. Creation du composant React ProfitabilityTracker.tsx
frontend_dir = os.path.abspath(os.path.join(os.getcwd(), "..", "frontend"))
if not os.path.exists(frontend_dir):
    frontend_dir = os.path.abspath(os.path.join(os.getcwd(), "frontend"))

tracker_path = os.path.join(frontend_dir, "src", "components", "ProfitabilityTracker.tsx")
page_path = os.path.join(frontend_dir, "src", "app", "page.tsx")

tracker_content = """
import React, { useState, useEffect } from 'react';
import { TrendingUp, ShoppingCart, Percent, PlusCircle, Check, AlertCircle, Building2 } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface ProjectProfit {
  client_id: string;
  client_name: string;
  revenue_ht: number;
  expenses_ht: number;
  margin_ht: number;
  margin_rate: number;
}

export default function ProfitabilityTracker() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Form state
  const [supplier, setSupplier] = useState("Cedeo");
  const [amount, setAmount] = useState("");
  const [selectedClient, setSelectedClient] = useState("");
  const [desc, setDesc] = useState("");

  const fetchData = async () => {
    try {
      const res = await axios.get(`${API_BASE}/profitability/?tenant_id=${TENANT_ID}`);
      setData(res.data);
    } catch (e) {
      console.error("Erreur chargement rentabilite:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const handleRefresh = () => fetchData();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const handleAddExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!amount || parseFloat(amount) <= 0) return;

    setSubmitting(true);
    try {
      await axios.post(`${API_BASE}/profitability/expense`, {
        tenant_id: TENANT_ID,
        client_id: selectedClient || null,
        supplier_name: supplier,
        description: desc || "Achat fournitures",
        amount_ht: parseFloat(amount)
      });
      setShowModal(false);
      setAmount("");
      setDesc("");
      fetchData();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (err) {
      console.error("Erreur ajout depense:", err);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading || !data) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse mt-8">
        <div className="h-6 bg-slate-200 rounded w-1/3 mb-4"></div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="h-24 bg-slate-100 rounded-xl"></div>
          <div className="h-24 bg-slate-100 rounded-xl"></div>
          <div className="h-24 bg-slate-100 rounded-xl"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden mt-8">
      {/* Header */}
      <div className="p-6 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-emerald-100 text-emerald-700 rounded-lg">
            <TrendingUp size={22} />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">
              Rentabilité des Chantiers & Marge Brute
            </h3>
            <p className="text-xs text-slate-500">
              Calcul en temps réel : Chiffre d'Affaires HT − Achats Fournisseurs (Cedeo, Point.P)
            </p>
          </div>
        </div>

        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold rounded-lg transition-all flex items-center justify-center gap-2 shadow-sm"
        >
          <PlusCircle size={15} />
          + Enregistrer Achat Matériel
        </button>
      </div>

      {/* KPI Cards */}
      <div className="p-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 bg-slate-50/30 border-b border-slate-100">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs text-slate-400 font-bold uppercase tracking-wider block mb-1">Marge Brute Globale</span>
          <div className="flex items-baseline gap-2">
            <span className={`text-2xl font-black ${data.global_margin_rate >= 50 ? 'text-emerald-600' : 'text-amber-600'}`}>
              {data.global_margin_rate}%
            </span>
            <span className="text-xs text-slate-500 font-medium">du CA HT</span>
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs text-slate-400 font-bold uppercase tracking-wider block mb-1">Bénéfice Brut Dégagé</span>
          <div className="text-2xl font-black text-slate-900">
            {data.global_margin_ht.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs text-slate-400 font-bold uppercase tracking-wider block mb-1">Total Facturé HT</span>
          <div className="text-2xl font-black text-blue-600">
            {data.total_revenue_ht.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs text-slate-400 font-bold uppercase tracking-wider block mb-1">Achats Matériel HT</span>
          <div className="text-2xl font-black text-rose-600">
            {data.total_expenses_ht.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
          </div>
        </div>
      </div>

      {/* Project Table */}
      <div className="p-6 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-400">
              <th className="pb-3">Chantier / Client</th>
              <th className="pb-3 text-right">CA Facturé HT</th>
              <th className="pb-3 text-right">Fournitures HT</th>
              <th className="pb-3 text-right">Marge Brute HT</th>
              <th className="pb-3 text-right">Taux de Marge</th>
              <th className="pb-3 text-center">Diagnostic</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.projects.map((p: ProjectProfit) => {
              const isExcellent = p.margin_rate >= 50;
              const isMedium = p.margin_rate >= 30 && p.margin_rate < 50;

              return (
                <tr key={p.client_id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-3.5 font-bold text-slate-800">{p.client_name}</td>
                  <td className="py-3.5 text-right font-medium text-slate-900">{p.revenue_ht.toLocaleString('fr-FR')} €</td>
                  <td className="py-3.5 text-right font-medium text-rose-600">{p.expenses_ht.toLocaleString('fr-FR')} €</td>
                  <td className="py-3.5 text-right font-bold text-slate-900">{p.margin_ht.toLocaleString('fr-FR')} €</td>
                  <td className="py-3.5 text-right font-bold">
                    <span className={isExcellent ? 'text-emerald-600' : isMedium ? 'text-amber-600' : 'text-slate-400'}>
                      {p.revenue_ht > 0 ? `${p.margin_rate}%` : '-'}
                    </span>
                  </td>
                  <td className="py-3.5 text-center">
                    <span className={`inline-block px-2.5 py-1 rounded-full text-[11px] font-bold ${
                      p.revenue_ht === 0
                        ? 'bg-slate-100 text-slate-500'
                        : isExcellent 
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' 
                          : isMedium 
                            ? 'bg-amber-50 text-amber-700 border border-amber-200' 
                            : 'bg-rose-50 text-rose-700 border border-rose-200'
                    }`}>
                      {p.revenue_ht === 0 ? 'Sans facturation' : isExcellent ? 'Marge Saine' : isMedium ? 'Moyenne' : 'À surveiller'}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Modal Ajout Dépense */}
      {showModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4 z-50 animate-in fade-in duration-200">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-100">
            <h4 className="text-lg font-bold text-slate-900 mb-1">
              Enregistrer un Achat Fournisseur
            </h4>
            <p className="text-xs text-slate-500 mb-4">
              Ce montant sera déduit du chantier pour calculer votre marge nette.
            </p>

            <form onSubmit={handleAddExpense} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Fournisseur</label>
                <select
                  value={supplier}
                  onChange={(e) => setSupplier(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm bg-white focus:ring-2 focus:ring-blue-500 outline-none"
                >
                  <option value="Cedeo">Cedeo (Sanitaire / Chauffage)</option>
                  <option value="Point.P">Point.P (Matériaux)</option>
                  <option value="Rexel">Rexel (Électricité)</option>
                  <option value="Brossette">Brossette</option>
                  <option value="Autre">Autre Quincaillerie</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Chantier rattaché</label>
                <select
                  value={selectedClient}
                  onChange={(e) => setSelectedClient(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm bg-white focus:ring-2 focus:ring-blue-500 outline-none"
                >
                  <option value="">-- Dépense générale d'atelier --</option>
                  {data.projects.map((p: ProjectProfit) => (
                    <option key={p.client_id} value={p.client_id}>
                      Chantier {p.client_name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Montant Fournitures HT (€)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  placeholder="Ex: 450.00"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Désignation (Optionnel)</label>
                <input
                  type="text"
                  placeholder="Ex: Raccords multicouche + vanne 1/4"
                  value={desc}
                  onChange={(e) => setDesc(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 outline-none"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 text-xs font-bold text-slate-500 hover:text-slate-800"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-lg transition-all"
                >
                  {submitting ? 'Enregistrement...' : 'Valider & Recalculer'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
"""

with open(tracker_path, "w", encoding="utf-8") as f:
    f.write(tracker_content.strip())
print(f"OK: Composant ProfitabilityTracker cree : {tracker_path}")

# 5. Insertion dans page.tsx
if os.path.exists(page_path):
    with open(page_path, "r", encoding="utf-8") as f:
        page_code = f.read()

    if "ProfitabilityTracker" not in page_code:
        if "import ClientsDirectory" in page_code:
            page_code = page_code.replace("import ClientsDirectory", "import ProfitabilityTracker from '@/components/ProfitabilityTracker';\nimport ClientsDirectory")
        else:
            page_code = "import ProfitabilityTracker from '@/components/ProfitabilityTracker';\n" + page_code

        if "<ClientsDirectory />" in page_code:
            page_code = page_code.replace("<ClientsDirectory />", "<ProfitabilityTracker />\n\n          <ClientsDirectory />")

        with open(page_path, "w", encoding="utf-8") as f:
            f.write(page_code)
        print("OK: ProfitabilityTracker integre dans page.tsx")
