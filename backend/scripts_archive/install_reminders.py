import os

backend_dir = os.getcwd()
frontend_dir = os.path.abspath(os.path.join(backend_dir, "..", "frontend"))

if not os.path.exists(frontend_dir):
    frontend_dir = os.path.abspath(os.path.join(backend_dir, "frontend"))

reminders_component_path = os.path.join(frontend_dir, "src", "components", "RemindersList.tsx")
page_path = os.path.join(frontend_dir, "src", "app", "page.tsx")

# 1. Création du composant RemindersList.tsx
reminders_content = """
import React, { useEffect, useState } from 'react';
import { AlertCircle, Check, X, Mail, Clock, Send, ShieldAlert, CheckCircle2 } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface ReminderItem {
  id: string;
  invoice_id?: string;
  invoice_number?: string;
  client_name?: string;
  amount_due?: number;
  total_ttc?: number;
  days_overdue?: number;
  status: string;
  suggested_action?: string;
  email_subject?: string;
  email_body?: string;
  created_at?: string;
}

export default function RemindersList() {
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const fetchReminders = async () => {
    try {
      const res = await axios.get(`${API_BASE}/reminders/?tenant_id=${TENANT_ID}`);
      const list = Array.isArray(res.data) ? res.data : (res.data.items || []);
      // Filter pending or active reminders
      setReminders(list.filter((r: ReminderItem) => r.status?.toLowerCase() === 'pending' || r.status?.toLowerCase() === 'draft' || !r.status));
    } catch (e) {
      console.error("Erreur chargement relances:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReminders();
    const handleRefresh = () => fetchReminders();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const handleApprove = async (id: string, clientName?: string) => {
    setActionLoading(id);
    setSuccessMsg(null);
    try {
      await axios.post(`${API_BASE}/reminders/${id}/approve`);
      setSuccessMsg(`Relance envoyée avec succès à ${clientName || 'ce client'} !`);
      setTimeout(() => setSuccessMsg(null), 4000);
      fetchReminders();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur approbation relance", e);
    } finally {
      setActionLoading(null);
    }
  };

  const handleCancel = async (id: string) => {
    setActionLoading(id);
    try {
      await axios.post(`${API_BASE}/reminders/${id}/cancel`);
      fetchReminders();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur annulation relance", e);
    } finally {
      setActionLoading(null);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse">
        <div className="h-6 bg-slate-200 rounded w-1/4 mb-4"></div>
        <div className="space-y-3">
          <div className="h-16 bg-slate-100 rounded"></div>
          <div className="h-16 bg-slate-100 rounded"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
      {/* Header */}
      <div className="p-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-amber-100 text-amber-700 rounded-lg">
            <ShieldAlert size={22} />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">
              Centre de Relances Intelligentes (Human-in-the-Loop)
            </h3>
            <p className="text-xs text-slate-500">
              L'IA prépare les emails conformes (pénalité 40 € incluse) — Vous validez avant envoi
            </p>
          </div>
        </div>
        <span className="px-3 py-1 bg-amber-50 text-amber-700 font-bold text-xs rounded-full border border-amber-200">
          {reminders.length} en attente
        </span>
      </div>

      {successMsg && (
        <div className="m-4 p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg flex items-center gap-2 text-sm">
          <CheckCircle2 size={18} />
          <span>{successMsg}</span>
        </div>
      )}

      {/* List */}
      <div className="p-6">
        {reminders.length === 0 ? (
          <div className="text-center py-8 text-slate-400">
            <CheckCircle2 size={40} className="mx-auto text-emerald-500 mb-2 opacity-80" />
            <p className="font-medium text-slate-600">Aucune facture en retard à relancer !</p>
            <p className="text-xs text-slate-400 mt-1">Votre trésorerie est à jour.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {reminders.map((r) => {
              const amount = r.amount_due || r.total_ttc || 0;
              return (
                <div
                  key={r.id}
                  className="p-4 rounded-xl border border-slate-200 hover:border-amber-300 hover:shadow-sm transition-all bg-white"
                >
                  <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    {/* Infos Client & Facture */}
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900 text-base">
                          {r.client_name || "Client"}
                        </span>
                        <span className="text-xs font-mono text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
                          Facture #{r.invoice_number || "F-2025"}
                        </span>
                        <span className="flex items-center gap-1 text-xs font-semibold text-rose-600 bg-rose-50 px-2 py-0.5 rounded-full border border-rose-100">
                          <Clock size={12} />
                          {r.days_overdue ? `+${r.days_overdue} jours de retard` : "Échéance dépassée"}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600">
                        {r.suggested_action || "Relance amiable niveau 1 - Mention indemnité forfaitaire 40€ (Art. L.441-6)"}
                      </p>
                      {r.email_subject && (
                        <div className="mt-2 text-xs bg-slate-50 p-2 rounded border border-slate-100 text-slate-700 font-mono">
                          <span className="font-semibold text-slate-500">Objet :</span> {r.email_subject}
                        </div>
                      )}
                    </div>

                    {/* Montant & Boutons d'Action */}
                    <div className="flex items-center justify-between lg:justify-end gap-4 pt-2 lg:pt-0 border-t lg:border-t-0 border-slate-100">
                      <div className="text-right">
                        <div className="text-xs uppercase tracking-wider text-slate-400 font-bold">À recouvrer</div>
                        <div className="text-xl font-bold text-slate-900">
                          {amount.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleCancel(r.id)}
                          disabled={actionLoading === r.id}
                          className="px-3 py-2 text-slate-500 hover:text-slate-800 hover:bg-slate-100 text-xs font-semibold rounded-lg transition-colors flex items-center gap-1 border border-slate-200"
                          title="Ignorer cette relance"
                        >
                          <X size={15} />
                          Ignorer
                        </button>

                        <button
                          onClick={() => handleApprove(r.id, r.client_name)}
                          disabled={actionLoading === r.id}
                          className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold rounded-lg transition-all shadow-sm flex items-center gap-1.5"
                        >
                          <Send size={14} />
                          {actionLoading === r.id ? "Envoi..." : "Valider & Envoyer"}
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
"""

with open(reminders_component_path, "w", encoding="utf-8") as f:
    f.write(reminders_content.strip())
print(f"OK: Composant cree : {reminders_component_path}")

# 2. Mise à jour de page.tsx pour inclure RemindersList
if os.path.exists(page_path):
    with open(page_path, "r", encoding="utf-8") as f:
        page_code = f.read()

    if "RemindersList" not in page_code:
        # Ajouter l'import
        import_stmt = "import RemindersList from '@/components/RemindersList';\n"
        if "from '@/components/UploadZone';" in page_code:
            page_code = page_code.replace("from '@/components/UploadZone';", "from '@/components/UploadZone';\nimport RemindersList from '@/components/RemindersList';")
        elif "from '../components/UploadZone';" in page_code:
            page_code = page_code.replace("from '../components/UploadZone';", "from '../components/UploadZone';\nimport RemindersList from '../components/RemindersList';")
        else:
            page_code = import_stmt + page_code

        # Insérer sous la UploadZone
        if "<UploadZone />" in page_code:
            page_code = page_code.replace("<UploadZone />", "<UploadZone />\n\n          {/* Centre de Relances Human-in-the-Loop */}\n          <RemindersList />")
        elif "<UploadZone" in page_code:
            # find end of UploadZone tag
            idx = page_code.find("<UploadZone")
            end_idx = page_code.find("/>", idx)
            if end_idx != -1:
                page_code = page_code[:end_idx+2] + "\n\n          <RemindersList />" + page_code[end_idx+2:]

        with open(page_path, "w", encoding="utf-8") as f:
            f.write(page_code)
        print(f"OK: RemindersList integre dans {page_path}")
    else:
        print("RemindersList etait deja present dans page.tsx")
else:
    print(f"Attention: {page_path} non trouve")
