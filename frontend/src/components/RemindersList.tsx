import React, { useEffect, useState } from 'react';
import { AlertCircle, Check, X, Mail, Clock, Send, ShieldAlert, CheckCircle2, MessageCircle } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
import { API_BASE } from '@/services/api';
interface ReminderItem {
  id: string;
  invoice_id?: string;
  invoice_number?: string;
  client_name?: string;
  client_phone?: string;
  amount_due?: number;
  total_ttc?: number;
  days_overdue?: number;
  status: string;
  suggested_action?: string;
}

const getWhatsAppLink = (phone: string | undefined, text: string) => {
  let cleanPhone = (phone || "").replace(/[^0-9]/g, "");
  if (cleanPhone.startsWith("0")) cleanPhone = "33" + cleanPhone.substring(1);
  const encoded = encodeURIComponent(text);
  return cleanPhone ? `https://wa.me/${cleanPhone}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
};

export default function RemindersList() {
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const fetchReminders = async () => {
    try {
      const res = await axios.get(`${API_BASE}/reminders/?tenant_id=${TENANT_ID}`);
      const list = Array.isArray(res.data) ? res.data : (res.data.items || []);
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
      setSuccessMsg(`Email de relance envoyé à ${clientName || 'ce client'} !`);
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
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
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
              Relance immédiate par WhatsApp ou validation de l'email officiel (avec pénalité 40 €)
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

      <div className="p-6">
        {reminders.length === 0 ? (
          <div className="text-center py-8 text-slate-400">
            <CheckCircle2 size={40} className="mx-auto text-emerald-500 mb-2 opacity-80" />
            <p className="font-medium text-slate-600">Aucune facture en retard à relancer !</p>
          </div>
        ) : (
          <div className="space-y-4">
            {reminders.map((r) => {
              const amount = r.amount_due || r.total_ttc || 0;
              const formattedAmount = amount.toLocaleString('fr-FR', { minimumFractionDigits: 2 });
              const waRelanceText = `Bonjour ${r.client_name || ''},\n\nSauf erreur de notre part, la facture n° ${r.invoice_number || ''} d'un montant de ${formattedAmount} € TTC arrivée à échéance reste en attente de règlement.\n\nPourriez-vous nous confirmer le paiement (virement ou chèque) ?\n\nBien cordialement,\nnotre entreprise`;

              return (
                <div
                  key={r.id}
                  className="p-4 rounded-xl border border-slate-200 hover:border-amber-300 hover:shadow-sm transition-all bg-white"
                >
                  <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900 text-base">{r.client_name || "Client"}</span>
                        <span className="text-xs font-mono text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
                          Facture #{r.invoice_number || "F-2025"}
                        </span>
                        <span className="flex items-center gap-1 text-xs font-semibold text-rose-600 bg-rose-50 px-2 py-0.5 rounded-full border border-rose-100">
                          <Clock size={12} />
                          {r.days_overdue ? `+${r.days_overdue} jours` : "En retard"}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600">
                        {r.suggested_action || "Relance amiable niveau 1 - Mention indemnité forfaitaire 40€ (Art. L.441-6)"}
                      </p>
                    </div>

                    <div className="flex items-center justify-between lg:justify-end gap-3 pt-2 lg:pt-0 border-t lg:border-t-0 border-slate-100">
                      <div className="text-right mr-2">
                        <div className="text-xs uppercase tracking-wider text-slate-400 font-bold">À recouvrer</div>
                        <div className="text-xl font-bold text-slate-900">{formattedAmount} €</div>
                      </div>

                      <a
                        href={getWhatsAppLink(r.client_phone, waRelanceText)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-3.5 py-2 bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-bold rounded-lg transition-all shadow-sm flex items-center gap-1.5"
                        title="Relancer instantanément par WhatsApp"
                      >
                        <MessageCircle size={15} />
                        Relance WhatsApp
                      </a>

                      <button
                        onClick={() => handleCancel(r.id)}
                        disabled={actionLoading === r.id}
                        className="px-2.5 py-2 text-slate-500 hover:text-slate-800 hover:bg-slate-100 text-xs font-semibold rounded-lg transition-colors border border-slate-200"
                        title="Ignorer"
                      >
                        <X size={15} />
                      </button>

                      <button
                        onClick={() => handleApprove(r.id, r.client_name)}
                        disabled={actionLoading === r.id}
                        className="px-3.5 py-2 bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold rounded-lg transition-all shadow-sm flex items-center gap-1.5"
                      >
                        <Send size={14} />
                        {actionLoading === r.id ? "Envoi..." : "Email Légal"}
                      </button>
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