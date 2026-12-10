"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";
import {
  FileText, CheckCircle, Clock, Share2, Copy, Download,
  ExternalLink, Sparkles, ShieldCheck, ChevronRight
, Mail, Send } from "lucide-react";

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

import { API_BASE } from '@/services/api';
const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function QuotesTable({ tenantId = "1f6bab05-2753-49da-a452-1c4ee6ea9a88", refreshTrigger = 0, onConverted }: { tenantId?: string; refreshTrigger?: number; onConverted?: () => void } = {}) {
  const [quotes, setQuotes] = useState<Quote[]>([]);
  
  const [sendingQuoteId, setSendingQuoteId] = useState<string | null>(null);

  const handleSendQuoteEmail = async (quoteId: string, quoteNum: string) => {
    try {
      setSendingQuoteId(quoteId);
      const res = await axios.post(`${API_BASE}/emails/send-quote/${quoteId}`);
      alert(`✉️ Devis ${quoteNum} envoyé avec succès par email !\nDestinataire: ${res.data?.recipient || 'Client'}`);
    } catch (err: any) {
      console.error("Erreur envoi devis email:", err);
      alert(err.response?.data?.detail || "Erreur lors de l'envoi de l'email.");
    } finally {
      setSendingQuoteId(null);
    }
  };

  const [loading, setLoading] = useState(true);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const fetchQuotes = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`${API_BASE}/quotes/`, {
        params: { tenant_id: TENANT_ID }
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
    const handleRefresh = () => fetchQuotes();
    window.addEventListener("refreshDashboard", handleRefresh);
    return () => window.removeEventListener("refreshDashboard", handleRefresh);
  }, []);

  const handleCopyLink = (quoteId: string) => {
    const url = `${window.location.origin}/sign/${quoteId}`;
    navigator.clipboard.writeText(url);
    setCopiedId(quoteId);
    setTimeout(() => setCopiedId(null), 2500);
  };

  const handleShareWhatsApp = (quote: Quote) => {
    const url = `${window.location.origin}/sign/${quote.id}`;
    const text = encodeURIComponent(
      `Bonjour ${quote.client_name},

Voici votre devis n° ${quote.quote_number} d'un montant de ${quote.total_ttc.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} € TTC.

Vous pouvez le consulter et le signer directement en ligne ici :
${url}

Restant à votre entière disposition.`
    );
    window.open(`https://wa.me/?text=${text}`, "_blank");
  };

  const handleDownloadPdf = async (quoteId: string, quoteNumber: string) => {
    try {
      const res = await axios.get(`${API_BASE}/quotes/${quoteId}/pdf?tenant_id=${TENANT_ID}`, {
        responseType: "blob"
      });
      const blob = new Blob([res.data], { type: "application/pdf" });
      const link = document.createElement("a");
      link.href = window.URL.createObjectURL(blob);
      link.setAttribute("download", `Devis_${quoteNumber || quoteId}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      alert("Erreur lors du téléchargement du PDF de devis");
    }
  };

  const handleGenerateDeposit = async (quoteId: string) => {
    try {
      const res = await axios.post(`${API_BASE}/quotes/${quoteId}/generate-deposit?tenant_id=${TENANT_ID}`);
      alert(`✅ Facture d'acompte ${res.data.invoice_number} de ${res.data.deposit_ttc} € TTC générée avec succès !`);
      window.dispatchEvent(new Event("refreshDashboard"));
    } catch (e) {
      alert("Erreur génération acompte");
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden mb-8">
      {/* Header */}
      <div className="p-5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <FileText className="w-5 h-5 text-blue-600" />
            Devis Émis & Validation en Ligne
          </h2>
          <p className="text-xs text-slate-500">
            Lien magique de signature WhatsApp & SMS, génération d'acompte de 30% automatique.
          </p>
        </div>
        <button
          onClick={fetchQuotes}
          className="text-xs font-semibold text-blue-600 hover:text-blue-800 transition"
        >
          🔄 Rafraîchir
        </button>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs text-slate-600">
          <thead className="bg-slate-50 text-slate-500 uppercase font-semibold border-b border-slate-200">
            <tr>
              <th className="py-3 px-4">N° Devis</th>
              <th className="py-3 px-4">Client</th>
              <th className="py-3 px-4 text-right">Total HT</th>
              <th className="py-3 px-4 text-right">Total TTC</th>
              <th className="py-3 px-4 text-center">Statut</th>
              <th className="py-3 px-4 text-right">Actions Terrain & Partage</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {quotes.map((q) => {
              const isSigned = q.status === "signed";
              return (
                <tr key={q.id} className="hover:bg-slate-50/80 transition">
                  <td className="py-3.5 px-4 font-bold text-slate-900">
                    {q.quote_number}
                  </td>
                  <td className="py-3.5 px-4 font-semibold text-slate-800">
                    {q.client_name}
                  </td>
                  <td className="py-3.5 px-4 text-right font-medium text-slate-700 font-mono">
                    {Number(q.total_ht || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                  </td>
                  <td className="py-3.5 px-4 text-right font-bold text-slate-900 font-mono">
                    {Number(q.total_ttc || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                  </td>
                  <td className="py-3.5 px-4 text-center">
                    {isSigned ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-800">
                        <CheckCircle className="w-3.5 h-3.5 text-emerald-600" /> Signé
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-800">
                        <Clock className="w-3.5 h-3.5 text-amber-600" /> En attente
                      </span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <div className="flex items-center justify-end gap-1.5 flex-wrap">
                      {/* WhatsApp Share */}
                      <button
                        onClick={() => handleShareWhatsApp(q)}
                        className="p-1.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 rounded-lg border border-emerald-200 transition"
                        title="Partager par WhatsApp"
                      >
                        <Share2 className="w-3.5 h-3.5" />
                      </button>

                      {/* Copy Link */}
                      <button
                        onClick={() => handleCopyLink(q.id)}
                        className="px-2 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-[11px] font-medium transition"
                        title="Copier le lien public de signature"
                      >
                        {copiedId === q.id ? "✓ Copié !" : "Lien"}
                      </button>

                      {/* Direct Public View */}
                      <a
                        href={`/sign/${q.id}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-1.5 bg-blue-50 hover:bg-blue-100 text-blue-700 rounded-lg border border-blue-200 transition"
                        title="Ouvrir la page de signature client"
                      >
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>

                      {/* PDF */}
                      <button
                        onClick={() => handleDownloadPdf(q.id, q.quote_number)}
                        className="px-2 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-[11px] font-medium transition"
                        title="Télécharger le PDF"
                      >
                        PDF
                      </button>

                      {/* Acompte button if signed */}
                      {isSigned && (
                        <button
                          onClick={() => handleGenerateDeposit(q.id)}
                          className="px-2.5 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-[11px] font-bold shadow-xs transition"
                          title="Générer la facture d'acompte de 30%"
                        >
                          Acompte 30%
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}

            {quotes.length === 0 && !loading && (
              <tr>
                <td colSpan={6} className="py-8 text-center text-slate-400">
                  Aucun devis créé pour l'instant. Dictez votre premier devis au micro ci-dessus !
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
