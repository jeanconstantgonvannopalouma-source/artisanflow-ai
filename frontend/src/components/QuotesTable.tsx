"use client";

import React, { useState, useEffect, useMemo } from "react";
import Link from "next/link";
import { supabase } from "@/lib/supabaseClient";
import {
  FileText, CheckCircle2, Clock, Copy, Download, ExternalLink,
  Sparkles, ShieldCheck, Mail, Send, CreditCard, Receipt,
  ArrowRight, TrendingUp, Percent, CheckCircle, AlertCircle, Trash2, Loader2
} from "lucide-react";

interface QuoteItem {
  id?: string;
  description: string;
  unit?: string;
  quantity: number;
  unit_price_ht: number;
  total_ht?: number;
}

interface Quote {
  id: string;
  quote_number: string;
  client_id?: string;
  clients?: { name?: string; email?: string; phone?: string; address?: string };
  total_ht: number;
  vat_rate: number;
  total_ttc: number;
  deposit_percentage?: number;
  deposit_amount?: number;
  status: "draft" | "sent" | "signed" | "rejected" | "converted";
  validity_months?: number;
  created_at: string;
  signed_at?: string;
  signed_by_name?: string;
  site_address?: string;
  quote_lines?: QuoteItem[];
}

interface QuotesTableProps {
  tenantId?: string;
  refreshTrigger?: number;
  onConverted?: () => void;
}

export default function QuotesTable({
  tenantId,
  refreshTrigger = 0,
  onConverted,
}: QuotesTableProps) {
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [loading, setLoading] = useState(true);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [actionSuccessMsg, setActionSuccessMsg] = useState<string | null>(null);
  const [filter, setFilter] = useState<"all" | "draft" | "signed" | "converted">("all");

  const fetchQuotes = async () => {
    if (!tenantId) {
      setQuotes([]);
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      const { data, error } = await supabase
        .from("quotes")
        .select(`
          id,
          quote_number,
          client_id,
          total_ht,
          vat_rate,
          total_ttc,
          deposit_percentage,
          deposit_amount,
          status,
          validity_months,
          created_at,
          signed_at,
          signed_by_name,
          site_address,
          clients (
            name,
            email,
            phone,
            address
          ),
          quote_lines (
            id,
            description,
            unit,
            quantity,
            unit_price_ht,
            total_ht
          )
        `)
        .eq("tenant_id", tenantId)
        .order("created_at", { ascending: false });

      if (error) throw error;
      setQuotes((data as any) || []);
    } catch (err: any) {
      console.error("Erreur chargement devis :", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuotes();
  }, [tenantId, refreshTrigger]);

  const handleDeleteQuote = async (quoteId: string, quoteNumber: string) => {
    if (!confirm(`Confirmer la suppression définitive du devis ${quoteNumber} ?`)) return;

    try {
      await supabase.from("quote_lines").delete().eq("quote_id", quoteId);
      const { error } = await supabase.from("quotes").delete().eq("id", quoteId).eq("tenant_id", tenantId);
      if (error) throw error;

      setActionSuccessMsg(`Devis ${quoteNumber} supprimé.`);
      setTimeout(() => setActionSuccessMsg(null), 3000);
      await fetchQuotes();
    } catch (err: any) {
      console.error("Erreur suppression:", err);
      alert("Erreur lors de la suppression du devis.");
    }
  };

  const handleCopySignLink = (quoteId: string) => {
    const origin = typeof window !== "undefined" ? window.location.origin : "";
    const signUrl = `${origin}/sign/${quoteId}`;
    navigator.clipboard.writeText(signUrl);
    setCopiedId(quoteId);
    setTimeout(() => setCopiedId(null), 2500);
  };

  const handleConvertToInvoice = async (quote: Quote) => {
    if (!tenantId) return;
    try {
      const invoiceNumber = `FACT-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`;

      // 1. Créer la facture
      const { data: invData, error: invErr } = await supabase
        .from("invoices")
        .insert({
          tenant_id: tenantId,
          client_id: quote.client_id,
          quote_id: quote.id,
          invoice_number: invoiceNumber,
          status: "pending",
          total_ht: quote.total_ht,
          total_tva: (quote.total_ht * (quote.vat_rate || 20)) / 100,
          total_ttc: quote.total_ttc,
          due_date: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
        })
        .select()
        .single();

      if (invErr) throw invErr;

      // 2. Mettre à jour le statut du devis
      await supabase
        .from("quotes")
        .update({ status: "converted" })
        .eq("id", quote.id)
        .eq("tenant_id", tenantId);

      setActionSuccessMsg(`Facture ${invoiceNumber} créée avec succès.`);
      setTimeout(() => setActionSuccessMsg(null), 3000);
      if (onConverted) onConverted();
      await fetchQuotes();
    } catch (err: any) {
      console.error("Erreur conversion facture:", err);
      alert("Erreur lors de la transformation en facture.");
    }
  };

  const filteredQuotes = useMemo(() => {
    if (filter === "all") return quotes;
    return quotes.filter((q) => q.status === filter);
  }, [quotes, filter]);

  return (
    <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm space-y-6">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-black text-slate-900 flex items-center gap-2">
            <FileText size={20} className="text-blue-600" />
            <span>Devis & Propositions Commerciales</span>
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Générez, faites signer en ligne et transformez vos devis en factures d'un clic.
          </p>
        </div>

        {/* Filtres rapides */}
        <div className="flex items-center gap-1.5 bg-slate-100 p-1 rounded-xl text-xs font-semibold">
          <button
            onClick={() => setFilter("all")}
            className={`px-3 py-1.5 rounded-lg transition ${
              filter === "all" ? "bg-white text-slate-900 shadow-sm font-bold" : "text-slate-500 hover:text-slate-800"
            }`}
          >
            Tous ({quotes.length})
          </button>
          <button
            onClick={() => setFilter("signed")}
            className={`px-3 py-1.5 rounded-lg transition ${
              filter === "signed" ? "bg-white text-emerald-700 shadow-sm font-bold" : "text-slate-500 hover:text-slate-800"
            }`}
          >
            Signés
          </button>
          <button
            onClick={() => setFilter("draft")}
            className={`px-3 py-1.5 rounded-lg transition ${
              filter === "draft" ? "bg-white text-slate-900 shadow-sm font-bold" : "text-slate-500 hover:text-slate-800"
            }`}
          >
            Brouillons
          </button>
        </div>
      </div>

      {actionSuccessMsg && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl flex items-center gap-2 text-emerald-800 text-xs font-semibold">
          <CheckCircle size={16} className="text-emerald-600 shrink-0" />
          <span>{actionSuccessMsg}</span>
        </div>
      )}

      {loading ? (
        <div className="py-12 text-center text-slate-400 text-xs font-medium flex items-center justify-center gap-2">
          <Loader2 size={16} className="animate-spin text-blue-600" />
          <span>Chargement sécurisé des devis...</span>
        </div>
      ) : filteredQuotes.length === 0 ? (
        <div className="py-12 text-center border-2 border-dashed border-slate-200 rounded-3xl bg-slate-50/50 p-6 space-y-3">
          <FileText size={36} className="mx-auto text-blue-500 mb-1" />
          <h3 className="text-sm font-bold text-slate-800">Aucun devis pour le moment</h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            Utilisez la zone de saisie rapide ci-dessus ou importez une prestation pour créer votre premier devis conforme.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-100 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                <th className="pb-3 px-2">Numéro</th>
                <th className="pb-3 px-2">Client / Chantier</th>
                <th className="pb-3 px-2">Montant HT</th>
                <th className="pb-3 px-2">TVA / TTC</th>
                <th className="pb-3 px-2">Statut</th>
                <th className="pb-3 px-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-medium text-slate-700">
              {filteredQuotes.map((q) => {
                const clientName = q.clients?.name || "Client Particulier";
                const isSigned = q.status === "signed";
                const isConverted = q.status === "converted";

                return (
                  <tr key={q.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-2 font-bold text-slate-900">
                      <span>{q.quote_number}</span>
                      <span className="block text-[10px] text-slate-400 font-normal">
                        {new Date(q.created_at).toLocaleDateString("fr-FR")}
                      </span>
                    </td>

                    <td className="py-3 px-2">
                      <span className="font-bold text-slate-900 block">{clientName}</span>
                      {q.site_address && (
                        <span className="text-[10px] text-slate-400 block truncate max-w-[180px]">
                          📍 {q.site_address}
                        </span>
                      )}
                    </td>

                    <td className="py-3 px-2 font-semibold">
                      {Number(q.total_ht || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                    </td>

                    <td className="py-3 px-2">
                      <span className="font-bold text-slate-900">
                        {Number(q.total_ttc || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                      </span>
                      <span className="block text-[10px] text-slate-400 font-normal">
                        TVA {q.vat_rate || 10}%
                      </span>
                    </td>

                    <td className="py-3 px-2">
                      {isSigned ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-50 text-emerald-700 font-bold rounded-lg text-[10px] border border-emerald-200">
                          <CheckCircle2 size={12} />
                          <span>Signé</span>
                        </span>
                      ) : isConverted ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-blue-50 text-blue-700 font-bold rounded-lg text-[10px] border border-blue-200">
                          <Receipt size={12} />
                          <span>Facturé</span>
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-amber-50 text-amber-700 font-bold rounded-lg text-[10px] border border-amber-200">
                          <Clock size={12} />
                          <span>En attente</span>
                        </span>
                      )}
                    </td>

                    <td className="py-3 px-2 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        {/* Lien signature client */}
                        <button
                          type="button"
                          onClick={() => handleCopySignLink(q.id)}
                          title="Copier le lien de signature mobile pour le client"
                          className="p-2 text-slate-500 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition"
                        >
                          {copiedId === q.id ? (
                            <span className="text-[10px] font-bold text-emerald-600">Copié !</span>
                          ) : (
                            <Copy size={14} />
                          )}
                        </button>

                        {/* Transformer en facture si signé */}
                        {isSigned && (
                          <button
                            type="button"
                            onClick={() => handleConvertToInvoice(q)}
                            title="Transformer en Facture"
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-[10px] font-bold transition shadow-sm"
                          >
                            <Receipt size={12} />
                            <span>Facturer</span>
                          </button>
                        )}

                        {/* Supprimer */}
                        <button
                          type="button"
                          onClick={() => handleDeleteQuote(q.id, q.quote_number)}
                          title="Supprimer ce devis"
                          className="p-2 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition"
                        >
                          <Trash2 size={14} />
                        </button>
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

