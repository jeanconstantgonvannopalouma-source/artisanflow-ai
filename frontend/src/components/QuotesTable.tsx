"use client";

import React, { useState, useEffect } from "react";
import api, { API_BASE } from "@/services/api";
import {
  FileText, CheckCircle, Clock, Share2, Copy, Download,
  ExternalLink, Sparkles, ShieldCheck, ChevronRight, Mail, Send
} from "lucide-react";

interface QuoteItem {
  reference?: string;
  title: string;
  description?: string;
  unit: string;
  quantity: number;
  unit_price_ht: number;
  vat_rate: number;
  total_ht?: number;
}

interface Quote {
  id: string;
  client_name: string;
  quote_number: string;
  total_ht: number;
  total_tva: number;
  total_ttc: number;
  status: string;
  signed_at?: string;
  signer_name?: string;
  items?: QuoteItem[];
}

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function QuotesTable({ tenantId = TENANT_ID, refreshTrigger = 0, onConverted }: { tenantId?: string; refreshTrigger?: number; onConverted?: () => void } = {}) {
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [loading, setLoading] = useState(true);
  const [sendingQuoteId, setSendingQuoteId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const fetchQuotes = async () => {
    try {
      setLoading(true);
      const res = await api.get('/quotes/', {
        params: { tenant_id: tenantId }
      });
      setQuotes(res.data);
    } catch (err) {
      console.error("Erreur chargement devis", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuotes();
  }, [tenantId, refreshTrigger]);

  const handleSendQuoteEmail = async (quoteId: string, quoteNum: string) => {
    try {
      setSendingQuoteId(quoteId);
      const res = await api.post(`/emails/send-quote/${quoteId}`);
      alert(`✉️ Devis ${quoteNum} envoyé avec succès par email !\nDestinataire: ${res.data?.recipient || 'Client'}`);
    } catch (err: any) {
      console.error("Erreur envoi devis email:", err);
      alert(err.response?.data?.detail || "Erreur lors de l'envoi de l'email.");
    } finally {
      setSendingQuoteId(null);
    }
  };

  const handleCopyLink = (quoteId: string) => {
    const link = `http://localhost:3000/sign/${quoteId}`;
    navigator.clipboard.writeText(link);
    setCopiedId(quoteId);
    setTimeout(() => setCopiedId(null), 2000);
  };

  if (loading) {
    return <div className="p-6 text-center text-slate-500">Chargement des devis...</div>;
  }

  if (quotes.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-slate-100 p-8 text-center">
        <FileText className="w-12 h-12 text-slate-300 mx-auto mb-3" />
        <h3 className="text-base font-medium text-slate-700">Aucun devis pour le moment</h3>
        <p className="text-sm text-slate-500 mt-1">Utilisez l'assistant vocal ou textuel ci-dessus pour générer votre premier devis.</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-100 overflow-hidden">
      <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
        <h3 className="font-bold text-slate-800">Devis récents ({quotes.length})</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs text-slate-600">
          <thead className="bg-slate-50 border-b border-slate-100 text-slate-700 uppercase font-semibold">
            <tr>
              <th className="px-4 py-3">N° Devis</th>
              <th className="px-4 py-3">Client</th>
              <th className="px-4 py-3">Montant TTC</th>
              <th className="px-4 py-3">Statut</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {quotes.map((q) => (
              <tr key={q.id} className="hover:bg-slate-50/50 transition">
                <td className="px-4 py-3 font-semibold text-slate-900">{q.quote_number}</td>
                <td className="px-4 py-3 font-medium text-slate-800">{q.client_name}</td>
                <td className="px-4 py-3 font-bold text-slate-900">{Number(q.total_ttc || 0).toFixed(2)} €</td>
                <td className="px-4 py-3">
                  <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                    q.status === 'signed' || q.status === 'accepted' ? 'bg-emerald-50 text-emerald-700' :
                    q.status === 'invoiced' ? 'bg-purple-50 text-purple-700' : 'bg-amber-50 text-amber-700'
                  }`}>
                    {q.status}
                  </span>
                </td>
                <td className="px-4 py-3 text-right space-x-2">
                  <button
                    onClick={() => handleCopyLink(q.id)}
                    className="inline-flex items-center gap-1 bg-slate-100 hover:bg-slate-200 text-slate-700 px-2.5 py-1 rounded-md text-[11px] font-medium transition"
                    title="Copier le lien client"
                  >
                    {copiedId === q.id ? <CheckCircle className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                    <span>Lien</span>
                  </button>
                  <button
                    onClick={() => handleSendQuoteEmail(q.id, q.quote_number)}
                    disabled={sendingQuoteId === q.id}
                    className="inline-flex items-center gap-1 bg-blue-50 hover:bg-blue-100 text-blue-700 px-2.5 py-1 rounded-md text-[11px] font-medium transition"
                  >
                    <Mail className="w-3.5 h-3.5" />
                    <span>{sendingQuoteId === q.id ? 'Envoi...' : 'Email'}</span>
                  </button>
                  <a
                    href={`${API_BASE}/quotes/${q.id}/pdf`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 bg-slate-50 hover:bg-slate-100 text-slate-600 px-2.5 py-1 rounded-md text-[11px] font-medium border border-slate-200 transition"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>PDF</span>
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
