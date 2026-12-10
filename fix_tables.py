import pathlib

cwd = pathlib.Path.cwd().resolve()
root = cwd.parent if cwd.name in ["backend", "frontend"] else cwd

# 1. Blindage de QuotesTable.tsx
quotes_path = root / "frontend" / "src" / "components" / "QuotesTable.tsx"
quotes_code = """\"use client\";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { FileText, Download, ArrowRight, Search } from 'lucide-react';

interface QuoteItem {
  id: string;
  number?: string;
  quote_number?: string;
  client_name?: string;
  total_ht?: number;
  total_tva?: number;
  total_ttc?: number;
  status?: string;
  created_at?: string;
}

export function QuotesTable({
  tenantId,
  refreshTrigger,
  onConverted,
}: {
  tenantId: string;
  refreshTrigger: number;
  onConverted?: () => void;
}) {
  const [quotes, setQuotes] = useState<QuoteItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [convertingId, setConvertingId] = useState<string | null>(null);

  const fetchQuotes = async () => {
    try {
      setLoading(true);
      const res = await api.get<QuoteItem[]>(`/quotes/?tenant_id=${tenantId}`);
      setQuotes(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error("Erreur chargement devis:", err);
      setQuotes([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuotes();
  }, [tenantId, refreshTrigger]);

  const handleDownloadPdf = (quoteId: string) => {
    window.open(`http://localhost:8000/api/v1/quotes/${quoteId}/pdf`, '_blank');
  };

  const handleConvertToInvoice = async (quoteId: string) => {
    try {
      setConvertingId(quoteId);
      await api.post(`/quotes/${quoteId}/convert-to-invoice`);
      await fetchQuotes();
      onConverted?.();
    } catch (err) {
      console.error("Erreur conversion devis:", err);
      alert("Erreur lors de la conversion du devis en facture.");
    } finally {
      setConvertingId(null);
    }
  };

  const safeQuotes = Array.isArray(quotes) ? quotes : [];
  const filtered = safeQuotes.filter((q) => {
    const num = (q.quote_number || q.number || '').toLowerCase();
    const client = (q.client_name || '').toLowerCase();
    const term = searchTerm.toLowerCase();
    return num.includes(term) || client.includes(term);
  });

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-500/10 text-blue-600 flex items-center justify-center">
            <FileText size={20} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-slate-900">Devis Récents</h2>
              <span className="px-2 py-0.5 text-xs font-bold bg-blue-50 text-blue-700 rounded-full">
                {safeQuotes.length}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Générez les PDF légaux ou convertissez vos devis en factures en 1 clic
            </p>
          </div>
        </div>

        <div className="relative">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Rechercher un devis..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-9 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 bg-slate-50/50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 w-full sm:w-56"
          />
        </div>
      </div>

      {loading ? (
        <div className="text-center py-8 text-slate-400 text-sm">Chargement des devis...</div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-8 text-slate-400 text-sm">
          {searchTerm ? "Aucun devis ne correspond à la recherche." : "Aucun devis enregistré pour le moment."}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-100 text-[12px] font-semibold text-slate-400 uppercase tracking-wider">
                <th className="py-3 px-3">N° Devis</th>
                <th className="py-3 px-3">Client</th>
                <th className="py-3 px-3">Montant HT</th>
                <th className="py-3 px-3">TVA</th>
                <th className="py-3 px-3">Total TTC</th>
                <th className="py-3 px-3">Statut</th>
                <th className="py-3 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {filtered.map((q) => {
                const isConverting = convertingId === q.id;
                const isConverted = q.status === 'converti';

                return (
                  <tr key={q.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-3 px-3 font-semibold text-slate-800">
                      {q.quote_number || q.number || 'DEVIS-SANS-NUM'}
                    </td>
                    <td className="py-3 px-3 text-slate-700">{q.client_name || 'Client Inconnu'}</td>
                    <td className="py-3 px-3 text-slate-600">{(q.total_ht ?? 0).toFixed(2)} €</td>
                    <td className="py-3 px-3 text-slate-600">{(q.total_tva ?? 0).toFixed(2)} €</td>
                    <td className="py-3 px-3 font-semibold text-slate-900">
                      {(q.total_ttc ?? 0).toFixed(2)} €
                    </td>
                    <td className="py-3 px-3">
                      <span
                        className={`text-xs px-2.5 py-1 rounded-full font-medium ${
                          isConverted
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-amber-50 text-amber-700 border border-amber-200/60'
                        }`}
                      >
                        {isConverted ? 'Facturé' : 'En attente'}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => handleDownloadPdf(q.id)}
                          className="inline-flex items-center gap-1 text-xs text-slate-600 hover:text-blue-600 bg-slate-100 hover:bg-blue-50 px-2.5 py-1.5 rounded-lg transition font-medium"
                          title="Télécharger le PDF légal"
                        >
                          <Download size={13} /> PDF
                        </button>
                        {!isConverted && (
                          <button
                            onClick={() => handleConvertToInvoice(q.id)}
                            disabled={isConverting}
                            className="inline-flex items-center gap-1 text-xs text-white bg-blue-600 hover:bg-blue-700 px-2.5 py-1.5 rounded-lg transition font-medium disabled:opacity-50"
                            title="Convertir en Facture"
                          >
                            <ArrowRight size={13} /> {isConverting ? '...' : 'Facturer'}
                          </button>
                        )}
                      </div>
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

export default QuotesTable;
"""
quotes_path.write_text(quotes_code, encoding="utf-8")
print("[OK] QuotesTable.tsx repare et securise.")

# 2. Blindage de InvoicesTable.tsx
invoices_path = root / "frontend" / "src" / "components" / "InvoicesTable.tsx"
invoices_code = """\"use client\";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { Receipt, Download, CheckCircle2, Search } from 'lucide-react';

interface InvoiceItem {
  id: string;
  number?: string;
  invoice_number?: string;
  client_name?: string;
  total_ht?: number;
  total_tva?: number;
  total_ttc?: number;
  due_date?: string;
  is_paid?: boolean;
  created_at?: string;
}

export function InvoicesTable({
  tenantId,
  refreshTrigger,
  onPaid,
}: {
  tenantId: string;
  refreshTrigger: number;
  onPaid?: () => void;
}) {
  const [invoices, setInvoices] = useState<InvoiceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [payingId, setPayingId] = useState<string | null>(null);

  const fetchInvoices = async () => {
    try {
      setLoading(true);
      const res = await api.get<InvoiceItem[]>(`/invoices/?tenant_id=${tenantId}`);
      setInvoices(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error("Erreur chargement factures:", err);
      setInvoices([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvoices();
  }, [tenantId, refreshTrigger]);

  const handleDownloadPdf = (invoiceId: string) => {
    window.open(`http://localhost:8000/api/v1/invoices/${invoiceId}/pdf`, '_blank');
  };

  const handleMarkAsPaid = async (invoiceId: string) => {
    try {
      setPayingId(invoiceId);
      await api.post(`/invoices/${invoiceId}/pay`);
      await fetchInvoices();
      onPaid?.();
    } catch (err) {
      console.error("Erreur encaissement facture:", err);
      alert("Erreur lors de l'enregistrement du paiement.");
    } finally {
      setPayingId(null);
    }
  };

  const safeInvoices = Array.isArray(invoices) ? invoices : [];
  const filtered = safeInvoices.filter((inv) => {
    const num = (inv.invoice_number || inv.number || '').toLowerCase();
    const client = (inv.client_name || '').toLowerCase();
    const term = searchTerm.toLowerCase();
    return num.includes(term) || client.includes(term);
  });

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-500/10 text-emerald-600 flex items-center justify-center">
            <Receipt size={20} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-slate-900">Factures & Encaissements</h2>
              <span className="px-2 py-0.5 text-xs font-bold bg-emerald-50 text-emerald-700 rounded-full">
                {safeInvoices.length}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Téléchargez vos factures ou encaissez-les pour mettre à jour vos créances
            </p>
          </div>
        </div>

        <div className="relative">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Rechercher une facture..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-9 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 bg-slate-50/50 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 w-full sm:w-56"
          />
        </div>
      </div>

      {loading ? (
        <div className="text-center py-8 text-slate-400 text-sm">Chargement des factures...</div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-8 text-slate-400 text-sm">
          {searchTerm ? "Aucune facture ne correspond à la recherche." : "Aucune facture enregistrée pour le moment."}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-100 text-[12px] font-semibold text-slate-400 uppercase tracking-wider">
                <th className="py-3 px-3">N° Facture</th>
                <th className="py-3 px-3">Client</th>
                <th className="py-3 px-3">Échéance</th>
                <th className="py-3 px-3">Montant TTC</th>
                <th className="py-3 px-3">Statut</th>
                <th className="py-3 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {filtered.map((inv) => {
                const isPaid = !!inv.is_paid;
                const isPaying = payingId === inv.id;

                return (
                  <tr key={inv.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-3 px-3 font-semibold text-slate-800">
                      {inv.invoice_number || inv.number || 'FACT-SANS-NUM'}
                    </td>
                    <td className="py-3 px-3 text-slate-700">{inv.client_name || 'Client Inconnu'}</td>
                    <td className="py-3 px-3 text-slate-500 text-xs">
                      {inv.due_date ? new Date(inv.due_date).toLocaleDateString('fr-FR') : '-'}
                    </td>
                    <td className="py-3 px-3 font-semibold text-slate-900">
                      {(inv.total_ttc ?? 0).toFixed(2)} €
                    </td>
                    <td className="py-3 px-3">
                      <span
                        className={`text-xs px-2.5 py-1 rounded-full font-medium ${
                          isPaid
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-red-50 text-red-700 border border-red-200/60'
                        }`}
                      >
                        {isPaid ? 'Payée' : 'En attente'}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => handleDownloadPdf(inv.id)}
                          className="inline-flex items-center gap-1 text-xs text-slate-600 hover:text-blue-600 bg-slate-100 hover:bg-blue-50 px-2.5 py-1.5 rounded-lg transition font-medium"
                          title="Télécharger le PDF légal"
                        >
                          <Download size={13} /> PDF
                        </button>
                        {!isPaid && (
                          <button
                            onClick={() => handleMarkAsPaid(inv.id)}
                            disabled={isPaying}
                            className="inline-flex items-center gap-1 text-xs text-white bg-emerald-600 hover:bg-emerald-700 px-2.5 py-1.5 rounded-lg transition font-medium disabled:opacity-50"
                            title="Encaisser"
                          >
                            <CheckCircle2 size={13} /> {isPaying ? '...' : 'Encaisser'}
                          </button>
                        )}
                      </div>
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

export default InvoicesTable;
"""
invoices_path.write_text(invoices_code, encoding="utf-8")
print("[OK] InvoicesTable.tsx repare et securise.")

print("\n>>> Les deux tables sont maintenant totalement securisees contre les erreurs de rendu !")
