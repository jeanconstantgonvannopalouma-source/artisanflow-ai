"use client";
import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { BellRing, XCircle, Send, MessageCircle, Clock, CheckCircle2, ChevronDown, ChevronUp } from 'lucide-react';

interface ReminderItem {
  id: string;
  invoice_id?: string;
  invoice_number?: string;
  client_name?: string;
  client_phone?: string;
  amount_due?: number;
  total_ttc?: number;
  days_overdue?: number;
  level?: string;
  status?: string;
  content?: string;
  body?: string;
  message?: string;
  subject?: string;
  created_at?: string;
}

export function RemindersQueue({
  tenantId,
  refreshTrigger,
  onUpdated,
}: {
  tenantId: string;
  refreshTrigger?: number;
  onUpdated?: () => void;
}) {
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const fetchReminders = async () => {
    try {
      setLoading(true);
      const res = await api.get<ReminderItem[]>(`/reminders/?tenant_id=${tenantId}`);
      const rawList = Array.isArray(res.data) ? res.data : (res.data as any)?.items || [];
      // On garde les relances en attente de validation
      const pendingList = rawList.filter((r: ReminderItem) => {
        const s = (r.status || 'draft').toLowerCase();
        return s === 'draft' || s === 'pending' || s === 'brouillon' || s === 'en_attente' || s === 'prepared';
      });
      setReminders(pendingList);
    } catch (err) {
      console.error("Erreur chargement relances:", err);
      setReminders([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReminders();
  }, [tenantId, refreshTrigger]);

  const handleApprove = async (id: string) => {
    try {
      setProcessingId(id);
      await api.post(`/reminders/${id}/approve`);
      await fetchReminders();
      onUpdated?.();
    } catch (err) {
      console.error("Erreur validation relance:", err);
      alert("Erreur lors de l'envoi de la relance.");
    } finally {
      setProcessingId(null);
    }
  };

  const handleCancel = async (id: string) => {
    try {
      setProcessingId(id);
      await api.post(`/reminders/${id}/cancel`);
      await fetchReminders();
      onUpdated?.();
    } catch (err) {
      console.error("Erreur annulation relance:", err);
    } finally {
      setProcessingId(null);
    }
  };

  const getWhatsAppLink = (phone?: string, clientName?: string, invoiceNum?: string, amount?: number) => {
    let cleanPhone = (phone || "").replace(/[^0-9]/g, "");
    if (cleanPhone.startsWith("0")) cleanPhone = "33" + cleanPhone.substring(1);
    const formattedAmount = (amount || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 });
    const text = `Bonjour ${clientName || ''},\n\nSauf erreur de notre part, la facture n° ${invoiceNum || ''} d'un montant de ${formattedAmount} € TTC reste en attente de règlement.\n\nPourriez-vous nous confirmer son traitement ?\n\nBien cordialement.`;
    return cleanPhone ? `https://wa.me/${cleanPhone}?text=${encodeURIComponent(text)}` : `https://wa.me/?text=${encodeURIComponent(text)}`;
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 mb-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-amber-500/10 text-amber-600 flex items-center justify-center font-bold">
            <BellRing size={20} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-slate-900">Relances en Attente</h2>
              <span className="px-2.5 py-0.5 text-xs font-bold bg-amber-100 text-amber-800 rounded-full border border-amber-200">
                Human-in-the-Loop ({reminders.length})
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Vérifiez et validez avant expédition par email ou relancez directement par WhatsApp
            </p>
          </div>
        </div>
      </div>

      {/* Body */}
      {loading ? (
        <div className="text-center py-8 text-slate-400 text-sm">Chargement des relances...</div>
      ) : reminders.length === 0 ? (
        <div className="text-center py-8 text-slate-400">
          <CheckCircle2 size={36} className="mx-auto text-emerald-500 mb-2 opacity-80" />
          <p className="font-semibold text-slate-700">Aucune relance en attente</p>
          <p className="text-xs text-slate-400">Toutes les factures échues sont à jour ou déjà relancées.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {reminders.map((r) => {
            const isProcessing = processingId === r.id;
            const isExpanded = expandedId === r.id;
            const amount = r.amount_due || r.total_ttc || 0;
            const messageBody = r.content || r.message || r.body || "Facture arrivée à échéance. Un rappel courtois a été préparé.";

            return (
              <div
                key={r.id}
                className="border border-slate-200 hover:border-amber-300 rounded-xl p-4 bg-slate-50/40 hover:bg-white transition-all shadow-xs"
              >
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  {/* Info principale */}
                  <div className="space-y-1.5 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-slate-900 text-sm">
                        {r.client_name || "Client Particulier"}
                      </span>
                      <span className="text-xs font-mono font-medium text-slate-600 bg-slate-200/60 px-2 py-0.5 rounded">
                        {r.invoice_number ? `Facture #${r.invoice_number}` : "Facture échue"}
                      </span>
                      <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">
                        {r.level || "R1"}
                      </span>
                      <span className="flex items-center gap-1 text-xs font-semibold text-rose-600 bg-rose-50 px-2 py-0.5 rounded-full border border-rose-100">
                        <Clock size={12} />
                        {r.days_overdue ? `+${r.days_overdue} j de retard` : "Échue"}
                      </span>
                    </div>

                    <p className="text-xs text-slate-600 line-clamp-1">
                      {r.subject || "Rappel : Facture en attente de règlement"}
                    </p>
                  </div>

                  {/* Montant & Actions */}
                  <div className="flex items-center justify-between lg:justify-end gap-3 pt-3 lg:pt-0 border-t lg:border-t-0 border-slate-200">
                    <div className="text-right mr-2">
                      <div className="text-[10px] uppercase font-bold text-slate-400">À recouvrer</div>
                      <div className="text-lg font-black text-slate-900">
                        {amount.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                      </div>
                    </div>

                    {/* Bouton WhatsApp */}
                    <a
                      href={getWhatsAppLink(r.client_phone, r.client_name, r.invoice_number, amount)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="px-3 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-lg transition-all shadow-xs flex items-center gap-1.5"
                      title="Envoyer un WhatsApp"
                    >
                      <MessageCircle size={15} />
                      <span className="hidden sm:inline">WhatsApp</span>
                    </a>

                    {/* Bouton Ignorer */}
                    <button
                      onClick={() => handleCancel(r.id)}
                      disabled={isProcessing}
                      className="p-2 text-slate-400 hover:text-slate-700 hover:bg-slate-200/50 rounded-lg transition disabled:opacity-50 border border-slate-200"
                      title="Ignorer cette relance"
                    >
                      <XCircle size={16} />
                    </button>

                    {/* Bouton Approuver Email */}
                    <button
                      onClick={() => handleApprove(r.id)}
                      disabled={isProcessing}
                      className="px-3.5 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-lg transition-all shadow-xs flex items-center gap-1.5 disabled:opacity-50"
                    >
                      <Send size={14} />
                      <span>{isProcessing ? "Envoi..." : "Valider Email"}</span>
                    </button>

                    {/* Toggle voir texte */}
                    <button
                      onClick={() => setExpandedId(isExpanded ? null : r.id)}
                      className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100"
                      title="Voir le texte du message"
                    >
                      {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                    </button>
                  </div>
                </div>

                {/* Détail du texte IA dépliable */}
                {isExpanded && (
                  <div className="mt-3 pt-3 border-t border-slate-200/70 text-xs text-slate-700 bg-white p-3 rounded-lg border border-slate-100 font-mono whitespace-pre-wrap">
                    {messageBody}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default RemindersQueue;
