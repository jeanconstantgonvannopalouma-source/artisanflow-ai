"use client";

import { createClient } from "@supabase/supabase-js";
import React, { useState, useEffect, useMemo } from "react";
import api, { API_BASE } from "@/services/api";
import {
  FileText,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  ExternalLink,
  Sparkles,
  ShieldCheck,
  Mail,
  Send,
  CreditCard,
  Receipt,
  ArrowRight,
  TrendingUp,
  Percent,
  CheckCircle,
  AlertCircle,
  Trash2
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
  created_at?: string;
}

const DEFAULT_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function QuotesTable({
  tenantId = DEFAULT_TENANT,
  refreshTrigger = 0,
  onConverted
}: {
  tenantId?: string;
  refreshTrigger?: number;
  onConverted?: () => void;
} = {}) {
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [loading, setLoading] = useState(true);
  const [sendingQuoteId, setSendingQuoteId] = useState<string | null>(null);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [actionSuccessMsg, setActionSuccessMsg] = useState<string | null>(null);

  const handleDeleteQuote = async (quoteId: string, quoteNumber: string) => {
    if (!window.confirm(`Êtes-vous sûr de vouloir supprimer définitivement le devis ${quoteNumber} ?`)) {
      return;
    }
    try {
      const supabase = createClient(
        process.env.NEXT_PUBLIC_SUPABASE_URL || "",
        process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || ""
      );
      // Supprimer les lignes d'abord puis le devis
      await supabase.from("quote_lines").delete().eq("quote_id", quoteId);
      const { error } = await supabase.from("quotes").delete().eq("id", quoteId);
      if (error) throw error;
      setActionSuccessMsg(`Devis ${quoteNumber} supprimé.`);
      await fetchQuotes();
    } catch (err: any) {
      console.error("Erreur suppression:", err);
      alert("Erreur lors de la suppression : " + (err.message || "Impossible de supprimer ce devis."));
    }
  };


  const fetchQuotes = async () => {
    try {
      setLoading(true);
      const res = await api.get("/quotes/", {
        params: { tenant_id: tenantId }
      });
      setQuotes(res.data || []);
    } catch (err) {
      console.error("Erreur chargement devis :", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuotes();
  }, [tenantId, refreshTrigger]);

  // Télémétrie commerciale
  const metrics = useMemo(() => {
    const totalCount = quotes.length;
    const totalTtcSum = quotes.reduce((acc, q) => acc + (Number(q.total_ttc) || 0), 0);
    const signedQuotes = quotes.filter((q) => q.status === "signed" || q.status === "accepted" || q.status === "invoiced");
    const signedTtcSum = signedQuotes.reduce((acc, q) => acc + (Number(q.total_ttc) || 0), 0);
    const deposit30Potential = Math.round(signedTtcSum * 0.30 * 100) / 100;
    const conversionRate = totalCount > 0 ? Math.round((signedQuotes.length / totalCount) * 100) : 0;

    return {
      totalCount,
      totalTtcSum,
      signedCount: signedQuotes.length,
      signedTtcSum,
      deposit30Potential,
      conversionRate
    };
  }, [quotes]);

  const handleCopyLink = (quoteId: string) => {
    const origin = typeof window !== "undefined" ? window.location.origin : "https://artisanflow-ai.fr";
    const link = `${origin}/sign/${quoteId}`;
    navigator.clipboard.writeText(link);
    setCopiedId(quoteId);
    setTimeout(() => setCopiedId(null), 2500);
  };

  const handleSendQuoteEmail = async (quoteId: string, quoteNum: string) => {
    try {
      setSendingQuoteId(quoteId);
      const res = await api.post(`/emails/send-quote/${quoteId}`);
      setActionSuccessMsg(`✉️ Devis ${quoteNum} expédié avec succès au client par email certifié !`);
      setTimeout(() => setActionSuccessMsg(null), 4000);
    } catch (err: any) {
      console.error("Erreur envoi devis email :", err);
      alert(err.response?.data?.detail || "Erreur lors de l'envoi de l'email.");
    } finally {
      setSendingQuoteId(null);
    }
  };

  const handleGenerateDeposit = async (quoteId: string, quoteNum: string) => {
    try {
      setProcessingId(quoteId);
      const res = await api.post(`/quotes/${quoteId}/generate-deposit`);
      setActionSuccessMsg(`⚡ Facture d'acompte 30% générée (${res.data?.invoice_number || 'Acompte'}) !`);
      setTimeout(() => setActionSuccessMsg(null), 4000);
      fetchQuotes();
      if (onConverted) onConverted();
    } catch (err: any) {
      console.error("Erreur génération acompte :", err);
      alert(err.response?.data?.detail || "Impossible de générer la facture d'acompte.");
    } finally {
      setProcessingId(null);
    }
  };

  const handleConvertToFinalInvoice = async (quoteId: string, quoteNum: string) => {
    if (!window.confirm(`Convertir le devis ${quoteNum} en facture de solde ? L'acompte de 30% sera automatiquement déduit.`)) {
      return;
    }
    try {
      setProcessingId(quoteId);
      const res = await api.post(`/quotes/${quoteId}/convert-to-invoice`);
      setActionSuccessMsg(`✅ Devis converti avec succès en Facture de solde (${res.data?.invoice_number}) !`);
      setTimeout(() => setActionSuccessMsg(null), 4000);
      fetchQuotes();
      if (onConverted) onConverted();
    } catch (err: any) {
      console.error("Erreur conversion facture solde :", err);
      alert(err.response?.data?.detail || "Impossible de convertir en facture de solde.");
    } finally {
      setProcessingId(null);
    }
  };

  if (loading) {
    return (
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-8 text-center text-slate-400">
        <div className="w-6 h-6 border-2 border-emerald-400 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
        <span className="text-xs font-mono uppercase tracking-wider">Chargement des devis certifiés...</span>
      </div>
    );
  }

  if (quotes.length === 0) {
    return (
      <div className="bg-slate-900/40 border border-slate-800/80 rounded-2xl p-10 text-center">
        <FileText className="w-12 h-12 text-slate-600 mx-auto mb-3" />
        <h3 className="text-base font-semibold text-slate-200">Aucun devis pour le moment</h3>
        <p className="text-xs text-slate-400 mt-1 max-w-md mx-auto">
          Dictez vos notes de chantier via le Cockpit Vocal IA pour générer instantanément votre premier devis conforme BTP.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Télémétrie commerciale & Cashflow */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-3.5 flex items-center justify-between">
          <div>
            <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Devis Actifs</div>
            <div className="text-lg font-black text-white mt-0.5">{metrics.totalCount}</div>
          </div>
          <div className="w-8 h-8 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
            <FileText className="w-4 h-4" />
          </div>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-3.5 flex items-center justify-between">
          <div>
            <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Engagements Signés</div>
            <div className="text-lg font-black text-emerald-400 mt-0.5">{metrics.signedTtcSum.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €</div>
          </div>
          <div className="w-8 h-8 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
            <ShieldCheck className="w-4 h-4" />
          </div>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-3.5 flex items-center justify-between">
          <div>
            <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Acomptes 30% Sécurisés</div>
            <div className="text-lg font-black text-amber-400 mt-0.5">{metrics.deposit30Potential.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €</div>
          </div>
          <div className="w-8 h-8 rounded-lg bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400">
            <CreditCard className="w-4 h-4" />
          </div>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-3.5 flex items-center justify-between">
          <div>
            <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Taux Conversion</div>
            <div className="text-lg font-black text-purple-400 mt-0.5">{metrics.conversionRate} %</div>
          </div>
          <div className="w-8 h-8 rounded-lg bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
            <TrendingUp className="w-4 h-4" />
          </div>
        </div>
      </div>

      {/* Toast d'action */}
      {actionSuccessMsg && (
        <div className="p-3 bg-emerald-950/60 border border-emerald-500/40 rounded-xl flex items-center gap-2 text-xs text-emerald-300 font-medium animate-in fade-in duration-200">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          <span>{actionSuccessMsg}</span>
        </div>
      )}

      {/* Table des devis */}
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden backdrop-blur shadow-xl">
        <div className="px-5 py-3.5 border-b border-slate-800 flex items-center justify-between bg-slate-900/90">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-emerald-400" />
            <h3 className="font-bold text-xs uppercase tracking-wider text-slate-200">
              Pipeline Devis & Signatures eIDAS ({quotes.length})
            </h3>
          </div>
          <span className="text-[10px] font-mono text-slate-400">Standard Factur-X BTP 2027</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/80 border-b border-slate-800 text-[10px] uppercase font-mono tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Réf Devis</th>
                <th className="px-4 py-3">Client</th>
                <th className="px-4 py-3">Montant HT</th>
                <th className="px-4 py-3">Total TTC</th>
                <th className="px-4 py-3">Acompte 30%</th>
                <th className="px-4 py-3">Statut eIDAS</th>
                <th className="px-4 py-3 text-right">Actions Commerciales</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {quotes.map((q) => {
                const isSigned = q.status === "signed" || q.status === "accepted";
                const isInvoiced = q.status === "invoiced";
                const deposit30 = Math.round((Number(q.total_ttc || 0) * 0.30) * 100) / 100;

                return (
                  <tr key={q.id} className="hover:bg-slate-800/40 transition">
                    <td className="px-4 py-3 font-mono font-bold text-white flex items-center gap-1.5">
                      <FileText className="w-3.5 h-3.5 text-slate-400" />
                      <span>{q.quote_number}</span>
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-200">
                      {q.client_name || "Client Particulier"}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">
                      {Number(q.total_ht || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €
                    </td>
                    <td className="px-4 py-3 font-mono font-bold text-emerald-400">
                      {Number(q.total_ttc || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €
                    </td>
                    <td className="px-4 py-3 font-mono text-amber-300">
                      {deposit30.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €
                    </td>
                    <td className="px-4 py-3">
                      {isSigned ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                          <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                          <span>Signé eIDAS</span>
                        </span>
                      ) : isInvoiced ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-semibold bg-purple-500/10 text-purple-400 border border-purple-500/30">
                          <Receipt className="w-3 h-3 text-purple-400" />
                          <span>Facturé Solde</span>
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/30">
                          <Clock className="w-3 h-3 text-amber-400" />
                          <span>En attente signature</span>
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5 flex-wrap justify-end">
                        {/* Copier lien de signature client */}
                        <button
                          onClick={() => handleCopyLink(q.id)}
                          className="inline-flex items-center gap-1 bg-slate-800 hover:bg-slate-700 text-slate-200 px-2 py-1 rounded-lg text-[11px] font-medium border border-slate-700 transition"
                          title="Copier le lien de signature tactile pour le client"
                        >
                          {copiedId === q.id ? (
                            <CheckCircle className="w-3 h-3 text-emerald-400" />
                          ) : (
                            <Copy className="w-3 h-3" />
                          )}
                          <span>{copiedId === q.id ? "Copié !" : "Lien"}</span>
                        </button>

                        {/* Ouvrir le portail client */}
                        <a
                          href={`/sign/${q.id}`}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 bg-slate-800 hover:bg-slate-700 text-slate-300 px-2 py-1 rounded-lg text-[11px] font-medium border border-slate-700 transition"
                          title="Tester le portail de signature tactile client"
                        >
                          <ExternalLink className="w-3 h-3" />
                          <span>Ouvrir</span>
                        </a>

                        {/* Envoi par email */}
                        <button
                          onClick={() => handleSendQuoteEmail(q.id, q.quote_number)}
                          disabled={sendingQuoteId === q.id}
                          className="inline-flex items-center gap-1 bg-blue-500/10 hover:bg-blue-500/20 text-blue-400 border border-blue-500/30 px-2 py-1 rounded-lg text-[11px] font-medium transition disabled:opacity-50"
                          title="Envoyer le devis au client par email avec lien eIDAS"
                        >
                          <Mail className="w-3 h-3" />
                          <span>{sendingQuoteId === q.id ? "Envoi..." : "Email"}</span>
                        </button>

                        {/* Action 1-clic : Générer Acompte 30% (uniquement si signé) */}
                        <button
                          onClick={() => handleGenerateDeposit(q.id, q.quote_number)}
                          disabled={processingId === q.id || (!isSigned && !isInvoiced)}
                          className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] font-medium transition ${
                            isSigned
                              ? "bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border border-amber-500/30 cursor-pointer"
                              : "bg-slate-800/50 text-slate-500 border border-slate-800 cursor-not-allowed opacity-50"
                          }`}
                          title={isSigned ? "Générer immédiatement la Facture d'acompte 30%" : "Le devis doit être signé par le client avant de facturer l'acompte"}
                        >
                          <CreditCard className="w-3 h-3" />
                          <span>Acompte 30%</span>
                        </button>

                        {/* Action 1-clic : Convertir en Facture de Solde (uniquement si signé) */}
                        <button
                          onClick={() => handleConvertToFinalInvoice(q.id, q.quote_number)}
                          disabled={processingId === q.id || isInvoiced || !isSigned}
                          className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] font-medium transition ${
                            isSigned && !isInvoiced
                              ? "bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 cursor-pointer"
                              : "bg-slate-800/50 text-slate-500 border border-slate-800 cursor-not-allowed opacity-40"
                          }`}
                          title={isInvoiced ? "Facture finale déjà émise" : (isSigned ? "Convertir en Facture finale (déduction automatique de l'acompte 30%)" : "Le devis doit être signé par le client")}
                        >
                          <Receipt className="w-3 h-3" />
                          <span>Facturer Solde</span>
                        </button>

                        {/* Télécharger PDF */}
                        <a
                          href={`${API_BASE}/quotes/${q.id}/pdf`}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 bg-slate-800/80 hover:bg-slate-700 text-slate-400 hover:text-slate-200 px-2 py-1 rounded-lg text-[11px] font-medium border border-slate-700/80 transition"
                          title="Télécharger le Devis PDF"
                        >
                          <Download className="w-3 h-3" />
                          <span>PDF</span>
                        </a>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
