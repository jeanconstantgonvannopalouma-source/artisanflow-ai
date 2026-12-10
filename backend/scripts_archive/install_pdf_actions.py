import os

backend_dir = os.getcwd()
frontend_dir = os.path.abspath(os.path.join(backend_dir, "..", "frontend"))
if not os.path.exists(frontend_dir):
    frontend_dir = os.path.abspath(os.path.join(backend_dir, "frontend"))

invoices_comp_path = os.path.join(frontend_dir, "src", "components", "InvoicesTable.tsx")
quotes_comp_path = os.path.join(frontend_dir, "src", "components", "QuotesTable.tsx")

# 1. Mise à jour InvoicesTable.tsx
invoices_content = """
import React, { useState, useEffect } from 'react';
import { FileText, Download, CheckCircle, Clock, AlertTriangle, Loader2 } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface Invoice {
  id: string;
  number?: string;
  invoice_number?: string;
  client_name?: string;
  total_ht?: number;
  total_ttc?: number;
  amount_due?: number;
  status: string;
  issue_date?: string;
  created_at?: string;
}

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
        <div className="space-y-3">
          <div className="h-12 bg-slate-100 rounded"></div>
          <div className="h-12 bg-slate-100 rounded"></div>
        </div>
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
            <p className="text-xs text-slate-500">Gestion des encaissements et téléchargement des PDF conformes</p>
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

              return (
                <tr key={inv.id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-4 px-6 font-mono font-bold text-slate-900">{num}</td>
                  <td className="py-4 px-6 font-medium text-slate-800">{inv.client_name || "Client"}</td>
                  <td className="py-4 px-6 text-right font-bold text-slate-900">
                    {(inv.total_ttc || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                  </td>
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
                      {!isPaid && (
                        <button
                          onClick={() => handleMarkPaid(inv.id)}
                          disabled={payingId === inv.id}
                          className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                          title="Encaisser cette facture"
                        >
                          {payingId === inv.id ? <Loader2 size={13} className="animate-spin" /> : <CheckCircle size={13} />}
                          Encaisser
                        </button>
                      )}

                      <button
                        onClick={() => handleDownloadPdf(inv.id, num)}
                        disabled={downloadingId === inv.id}
                        className="px-3 py-1.5 bg-slate-100 hover:bg-blue-50 hover:text-blue-600 text-slate-700 rounded-lg text-xs font-semibold transition-all flex items-center gap-1 border border-slate-200"
                        title="Télécharger le PDF légal SMABTP"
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

with open(invoices_comp_path, "w", encoding="utf-8") as f:
    f.write(invoices_content.strip())
print(f"OK: InvoicesTable mis a jour : {invoices_comp_path}")

# 2. Mise à jour QuotesTable.tsx
quotes_content = """
import React, { useState, useEffect } from 'react';
import { FileSpreadsheet, Download, ArrowRight, Check, Loader2, Sparkles } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface Quote {
  id: string;
  quote_number?: string;
  client_name?: string;
  total_ht?: number;
  total_ttc?: number;
  status: string;
  created_at?: string;
}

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
        <div className="space-y-3">
          <div className="h-12 bg-slate-100 rounded"></div>
        </div>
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
            <p className="text-xs text-slate-500">Signature client et conversion en facture en 1 clic</p>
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

              return (
                <tr key={q.id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-4 px-6 font-mono font-bold text-slate-900">{num}</td>
                  <td className="py-4 px-6 font-medium text-slate-800">{q.client_name || "Client"}</td>
                  <td className="py-4 px-6 text-right font-bold text-slate-900">
                    {(q.total_ttc || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                  </td>
                  <td className="py-4 px-6 text-center">
                    <span className="inline-block px-2.5 py-1 rounded-full text-xs font-bold bg-indigo-50 text-indigo-700 border border-indigo-200">
                      {isAccepted ? 'Accepté' : 'En attente'}
                    </span>
                  </td>
                  <td className="py-4 px-6 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        onClick={() => handleConvertToInvoice(q.id)}
                        disabled={convertingId === q.id}
                        className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                        title="Transformer en facture à émettre"
                      >
                        {convertingId === q.id ? <Loader2 size={13} className="animate-spin" /> : <ArrowRight size={13} />}
                        Convertir en Facture
                      </button>

                      <button
                        onClick={() => handleDownloadPdf(q.id, num)}
                        disabled={downloadingId === q.id}
                        className="px-3 py-1.5 bg-slate-100 hover:bg-indigo-50 hover:text-indigo-600 text-slate-700 rounded-lg text-xs font-semibold transition-all flex items-center gap-1 border border-slate-200"
                        title="Télécharger le PDF avec mention Bon pour accord"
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

with open(quotes_comp_path, "w", encoding="utf-8") as f:
    f.write(quotes_content.strip())
print(f"OK: QuotesTable mis a jour : {quotes_comp_path}")
