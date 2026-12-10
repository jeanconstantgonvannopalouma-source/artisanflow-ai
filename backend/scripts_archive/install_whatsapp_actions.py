import os

backend_dir = os.getcwd()
frontend_dir = os.path.abspath(os.path.join(backend_dir, "..", "frontend"))
if not os.path.exists(frontend_dir):
    frontend_dir = os.path.abspath(os.path.join(backend_dir, "frontend"))

quotes_path = os.path.join(frontend_dir, "src", "components", "QuotesTable.tsx")
invoices_path = os.path.join(frontend_dir, "src", "components", "InvoicesTable.tsx")
reminders_path = os.path.join(frontend_dir, "src", "components", "RemindersList.tsx")

# Helper pour formater le numéro WhatsApp (336...)
helper_wa_code = """
const getWhatsAppLink = (phone: string | undefined, text: string) => {
  let cleanPhone = (phone || "").replace(/[^0-9]/g, "");
  if (cleanPhone.startsWith("0")) {
    cleanPhone = "33" + cleanPhone.substring(1);
  }
  const encoded = encodeURIComponent(text);
  return cleanPhone ? `https://wa.me/${cleanPhone}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
};
"""

# 1. Mise à jour QuotesTable.tsx avec WhatsApp
quotes_content = """
import React, { useState, useEffect } from 'react';
import { FileSpreadsheet, Download, ArrowRight, Loader2, MessageCircle } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface Quote {
  id: string;
  quote_number?: string;
  client_name?: string;
  client_phone?: string;
  total_ht?: number;
  total_ttc?: number;
  status: string;
}

const getWhatsAppLink = (phone: string | undefined, text: string) => {
  let cleanPhone = (phone || "").replace(/[^0-9]/g, "");
  if (cleanPhone.startsWith("0")) cleanPhone = "33" + cleanPhone.substring(1);
  const encoded = encodeURIComponent(text);
  return cleanPhone ? `https://wa.me/${cleanPhone}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
};

export default function QuotesTable() {
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [convertingId, setConvertingId] = useState<string | null>(null);

  const fetchQuotes = async () => {
    try {
      const res = await axios.get(`${API_BASE}/quotes/?tenant_id=${TENANT_ID}`);
      const list = Array.isArray(res.data) ? res.data : (res.data.items || []);
      setQuotes(list);
    } catch (e) {
      console.error("Erreur chargement devis:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuotes();
    const handleRefresh = () => fetchQuotes();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const handleDownloadPdf = async (id: string, number?: string) => {
    setDownloadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/quotes/${id}/pdf`, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `Devis_${number || id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur telechargement PDF devis:", e);
    } finally {
      setDownloadingId(null);
    }
  };

  const handleConvertToInvoice = async (id: string) => {
    setConvertingId(id);
    try {
      await axios.post(`${API_BASE}/quotes/${id}/convert-to-invoice`);
      fetchQuotes();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur conversion devis:", e);
    } finally {
      setConvertingId(null);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse">
        <div className="h-6 bg-slate-200 rounded w-1/4 mb-4"></div>
        <div className="h-12 bg-slate-100 rounded"></div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
      <div className="p-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-indigo-100 text-indigo-700 rounded-lg">
            <FileSpreadsheet size={22} />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">Devis & Propositions</h3>
            <p className="text-xs text-slate-500">Envoi WhatsApp direct, signature client et conversion en facture</p>
          </div>
        </div>
        <span className="px-3 py-1 bg-indigo-50 text-indigo-700 font-bold text-xs rounded-full border border-indigo-200">
          {quotes.length} devis
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-400 bg-slate-50/30">
              <th className="py-3.5 px-6">N° Devis</th>
              <th className="py-3.5 px-6">Client</th>
              <th className="py-3.5 px-6 text-right">Montant TTC</th>
              <th className="py-3.5 px-6 text-center">Statut</th>
              <th className="py-3.5 px-6 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {quotes.map((q) => {
              const num = q.quote_number || "DEV-2025";
              const isAccepted = q.status?.toLowerCase() === 'accepted' || q.status?.toLowerCase() === 'accepté';
              const amount = (q.total_ttc || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 });
              const waText = `Bonjour ${q.client_name || ''},\\n\\nMarc Plomberie SARL vous transmet votre devis n° ${num} d'un montant de ${amount} € TTC pour vos travaux.\\n\\nN'hésitez pas si vous avez des questions ou pour valider l'intervention.`;

              return (
                <tr key={q.id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-4 px-6 font-mono font-bold text-slate-900">{num}</td>
                  <td className="py-4 px-6 font-medium text-slate-800">{q.client_name || "Client"}</td>
                  <td className="py-4 px-6 text-right font-bold text-slate-900">{amount} €</td>
                  <td className="py-4 px-6 text-center">
                    <span className="inline-block px-2.5 py-1 rounded-full text-xs font-bold bg-indigo-50 text-indigo-700 border border-indigo-200">
                      {isAccepted ? 'Accepté' : 'En attente'}
                    </span>
                  </td>
                  <td className="py-4 px-6 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <a
                        href={getWhatsAppLink(q.client_phone, waText)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-3 py-1.5 bg-emerald-500 hover:bg-emerald-600 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                        title="Envoyer ce devis par WhatsApp"
                      >
                        <MessageCircle size={14} />
                        WhatsApp
                      </a>

                      <button
                        onClick={() => handleConvertToInvoice(q.id)}
                        disabled={convertingId === q.id}
                        className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                        title="Transformer en facture à émettre"
                      >
                        {convertingId === q.id ? <Loader2 size={13} className="animate-spin" /> : <ArrowRight size={13} />}
                        Facturer
                      </button>

                      <button
                        onClick={() => handleDownloadPdf(q.id, num)}
                        disabled={downloadingId === q.id}
                        className="px-3 py-1.5 bg-slate-100 hover:bg-indigo-50 hover:text-indigo-600 text-slate-700 rounded-lg text-xs font-semibold transition-all flex items-center gap-1 border border-slate-200"
                        title="Télécharger le PDF légal"
                      >
                        {downloadingId === q.id ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}
                        PDF
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
"""

with open(quotes_path, "w", encoding="utf-8") as f:
    f.write(quotes_content.strip())
print(f"OK: QuotesTable WhatsApp integre : {quotes_path}")

# 2. Mise à jour InvoicesTable.tsx avec WhatsApp
invoices_content = """
import React, { useState, useEffect } from 'react';
import { FileText, Download, CheckCircle, Clock, AlertTriangle, Loader2, MessageCircle } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface Invoice {
  id: string;
  number?: string;
  invoice_number?: string;
  client_name?: string;
  client_phone?: string;
  total_ht?: number;
  total_ttc?: number;
  status: string;
}

const getWhatsAppLink = (phone: string | undefined, text: string) => {
  let cleanPhone = (phone || "").replace(/[^0-9]/g, "");
  if (cleanPhone.startsWith("0")) cleanPhone = "33" + cleanPhone.substring(1);
  const encoded = encodeURIComponent(text);
  return cleanPhone ? `https://wa.me/${cleanPhone}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
};

export default function InvoicesTable() {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [payingId, setPayingId] = useState<string | null>(null);

  const fetchInvoices = async () => {
    try {
      const res = await axios.get(`${API_BASE}/invoices/?tenant_id=${TENANT_ID}`);
      const list = Array.isArray(res.data) ? res.data : (res.data.items || []);
      setInvoices(list);
    } catch (e) {
      console.error("Erreur chargement factures:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvoices();
    const handleRefresh = () => fetchInvoices();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const handleDownloadPdf = async (id: string, number?: string) => {
    setDownloadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/invoices/${id}/pdf`, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `Facture_${number || id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur telechargement PDF facture:", e);
    } finally {
      setDownloadingId(null);
    }
  };

  const handleMarkPaid = async (id: string) => {
    setPayingId(id);
    try {
      await axios.post(`${API_BASE}/invoices/${id}/pay`);
      fetchInvoices();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur encaissement facture:", e);
    } finally {
      setPayingId(null);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse">
        <div className="h-6 bg-slate-200 rounded w-1/4 mb-4"></div>
        <div className="h-12 bg-slate-100 rounded"></div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
      <div className="p-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-blue-100 text-blue-700 rounded-lg">
            <FileText size={22} />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">Factures Récentes</h3>
            <p className="text-xs text-slate-500">Envoi WhatsApp direct, encaissement et téléchargement des PDF</p>
          </div>
        </div>
        <span className="px-3 py-1 bg-blue-50 text-blue-700 font-bold text-xs rounded-full border border-blue-200">
          {invoices.length} factures
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-400 bg-slate-50/30">
              <th className="py-3.5 px-6">N° Facture</th>
              <th className="py-3.5 px-6">Client</th>
              <th className="py-3.5 px-6 text-right">Montant TTC</th>
              <th className="py-3.5 px-6 text-center">Statut</th>
              <th className="py-3.5 px-6 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {invoices.map((inv) => {
              const num = inv.number || inv.invoice_number || "FAC-2025";
              const isPaid = inv.status?.toLowerCase() === 'paid' || inv.status?.toLowerCase() === 'payée';
              const isOverdue = inv.status?.toLowerCase() === 'overdue' || inv.status?.toLowerCase() === 'en retard';
              const amount = (inv.total_ttc || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 });
              const waText = `Bonjour ${inv.client_name || ''},\\n\\nMarc Plomberie SARL vous transmet votre facture n° ${num} d'un montant de ${amount} € TTC pour les travaux réalisés.\\n\\nMerci pour votre confiance !`;

              return (
                <tr key={inv.id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-4 px-6 font-mono font-bold text-slate-900">{num}</td>
                  <td className="py-4 px-6 font-medium text-slate-800">{inv.client_name || "Client"}</td>
                  <td className="py-4 px-6 text-right font-bold text-slate-900">{amount} €</td>
                  <td className="py-4 px-6 text-center">
                    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold ${
                      isPaid
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : isOverdue
                          ? 'bg-rose-50 text-rose-700 border border-rose-200'
                          : 'bg-amber-50 text-amber-700 border border-amber-200'
                    }`}>
                      {isPaid ? <CheckCircle size={13} /> : isOverdue ? <AlertTriangle size={13} /> : <Clock size={13} />}
                      {isPaid ? 'Payée' : isOverdue ? 'En retard' : 'En attente'}
                    </span>
                  </td>
                  <td className="py-4 px-6 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <a
                        href={getWhatsAppLink(inv.client_phone, waText)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-3 py-1.5 bg-emerald-500 hover:bg-emerald-600 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                        title="Transmettre la facture par WhatsApp"
                      >
                        <MessageCircle size={14} />
                        WhatsApp
                      </a>

                      {!isPaid && (
                        <button
                          onClick={() => handleMarkPaid(inv.id)}
                          disabled={payingId === inv.id}
                          className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                        >
                          {payingId === inv.id ? <Loader2 size={13} className="animate-spin" /> : <CheckCircle size={13} />}
                          Encaisser
                        </button>
                      )}

                      <button
                        onClick={() => handleDownloadPdf(inv.id, num)}
                        disabled={downloadingId === inv.id}
                        className="px-3 py-1.5 bg-slate-100 hover:bg-blue-50 hover:text-blue-600 text-slate-700 rounded-lg text-xs font-semibold transition-all flex items-center gap-1 border border-slate-200"
                      >
                        {downloadingId === inv.id ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}
                        PDF
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
"""

with open(invoices_path, "w", encoding="utf-8") as f:
    f.write(invoices_content.strip())
print(f"OK: InvoicesTable WhatsApp integre : {invoices_path}")

# 3. Mise à jour RemindersList.tsx avec Relance WhatsApp Directe
reminders_content = """
import React, { useEffect, useState } from 'react';
import { AlertCircle, Check, X, Mail, Clock, Send, ShieldAlert, CheckCircle2, MessageCircle } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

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
              const waRelanceText = `Bonjour ${r.client_name || ''},\\n\\nSauf erreur de notre part, la facture n° ${r.invoice_number || ''} d'un montant de ${formattedAmount} € TTC arrivée à échéance reste en attente de règlement.\\n\\nPourriez-vous nous confirmer le paiement (virement ou chèque) ?\\n\\nBien cordialement,\\nMarc Plomberie SARL`;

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
"""

with open(reminders_path, "w", encoding="utf-8") as f:
    f.write(reminders_content.strip())
print(f"OK: RemindersList WhatsApp integre : {reminders_path}")
