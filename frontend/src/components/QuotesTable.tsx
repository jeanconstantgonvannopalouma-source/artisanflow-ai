"use client";

import React, { useState, useEffect, useMemo } from "react";
import { supabase } from "@/lib/supabaseClient";
import {
  FileText, CheckCircle2, Clock, Copy, Plus, X,
  Receipt, CheckCircle, AlertCircle, Trash2, Loader2, Sparkles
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
  created_at: string;
  signed_at?: string;
  site_address?: string;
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

  // Modale de création rapide
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newClientName, setNewClientName] = useState("");
  const [newClientEmail, setNewClientEmail] = useState("");
  const [newSiteAddress, setNewSiteAddress] = useState("");
  const [newVatRate, setNewVatRate] = useState(10);
  const [newLineDesc, setNewLineDesc] = useState("Prestation travaux BTP");
  const [newLineQty, setNewLineQty] = useState(1);
  const [newLinePrice, setNewLinePrice] = useState(850);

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
          created_at,
          signed_at,
          site_address,
          clients (
            name,
            email,
            phone,
            address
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

  const handleCreateQuote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tenantId || !newClientName.trim()) return;

    setCreating(true);
    try {
      // 1. Créer le client
      let clientId = null;
      const { data: clientData } = await supabase
        .from("clients")
        .insert({
          tenant_id: tenantId,
          name: newClientName.trim(),
          email: newClientEmail.trim() || null,
          address: newSiteAddress.trim() || null,
        })
        .select("id")
        .single();

      if (clientData) clientId = clientData.id;

      // 2. Calculs
      const totalHT = newLineQty * newLinePrice;
      const totalTTC = totalHT * (1 + newVatRate / 100);
      const quoteNumber = `DEV-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`;

      // 3. Insérer le devis
      const { data: quoteData, error: quoteErr } = await supabase
        .from("quotes")
        .insert({
          tenant_id: tenantId,
          client_id: clientId,
          quote_number: quoteNumber,
          status: "draft",
          total_ht: totalHT,
          vat_rate: newVatRate,
          total_ttc: totalTTC,
          deposit_percentage: 30,
          deposit_amount: totalTTC * 0.3,
          site_address: newSiteAddress || null,
          validity_months: 3,
          reminders_enabled: true,
        })
        .select("id")
        .single();

      if (quoteErr) throw quoteErr;

      // 4. Insérer la ligne
      await supabase.from("quote_lines").insert({
        quote_id: quoteData.id,
        description: newLineDesc,
        quantity: newLineQty,
        unit: "forfait",
        unit_price_ht: newLinePrice,
        total_ht: totalHT,
        position: 1,
      });

      setShowCreateModal(false);
      setNewClientName("");
      setNewClientEmail("");
      setNewSiteAddress("");
      setActionSuccessMsg(`Devis ${quoteNumber} créé avec succès !`);
      setTimeout(() => setActionSuccessMsg(null), 3000);
      await fetchQuotes();
    } catch (err: any) {
      alert("Erreur création devis : " + err.message);
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteQuote = async (quoteId: string, quoteNumber: string) => {
    if (!confirm(`Confirmer la suppression du devis ${quoteNumber} ?`)) return;
    try {
      await supabase.from("quote_lines").delete().eq("quote_id", quoteId);
      await supabase.from("quotes").delete().eq("id", quoteId).eq("tenant_id", tenantId);
      setActionSuccessMsg(`Devis ${quoteNumber} supprimé.`);
      setTimeout(() => setActionSuccessMsg(null), 3000);
      await fetchQuotes();
    } catch (err: any) {
      alert("Erreur suppression devis.");
    }
  };

  const handleCopySignLink = (quoteId: string) => {
    const origin = typeof window !== "undefined" ? window.location.origin : "";
    navigator.clipboard.writeText(`${origin}/sign/${quoteId}`);
    setCopiedId(quoteId);
    setTimeout(() => setCopiedId(null), 2500);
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

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold transition shadow-md shadow-blue-500/20"
          >
            <Plus size={16} />
            <span>Nouveau Devis</span>
          </button>

          <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-xl text-xs font-semibold">
            <button
              onClick={() => setFilter("all")}
              className={`px-2.5 py-1 rounded-lg transition ${
                filter === "all" ? "bg-white text-slate-900 shadow-xs font-bold" : "text-slate-500"
              }`}
            >
              Tous ({quotes.length})
            </button>
            <button
              onClick={() => setFilter("signed")}
              className={`px-2.5 py-1 rounded-lg transition ${
                filter === "signed" ? "bg-white text-emerald-700 shadow-xs font-bold" : "text-slate-500"
              }`}
            >
              Signés
            </button>
          </div>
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
          <span>Chargement des devis...</span>
        </div>
      ) : filteredQuotes.length === 0 ? (
        <div className="py-12 text-center border-2 border-dashed border-slate-200 rounded-3xl bg-slate-50/50 p-6 space-y-3">
          <FileText size={36} className="mx-auto text-blue-500 mb-1" />
          <h3 className="text-sm font-bold text-slate-800">Aucun devis pour le moment</h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            Créez votre premier devis BTP officiel en moins d'une minute avec mentions légales Factur-X.
          </p>
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold shadow-md shadow-blue-500/20 transition"
          >
            <Plus size={16} />
            <span>Créer mon 1er Devis BTP</span>
          </button>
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
              {filteredQuotes.map((q) => (
                <tr key={q.id} className="hover:bg-slate-50/80 transition">
                  <td className="py-3 px-2 font-bold text-slate-900">
                    <span>{q.quote_number}</span>
                    <span className="block text-[10px] text-slate-400 font-normal">
                      {new Date(q.created_at).toLocaleDateString("fr-FR")}
                    </span>
                  </td>
                  <td className="py-3 px-2">
                    <span className="font-bold text-slate-900 block">{q.clients?.name || "Client"}</span>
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
                    <span className="block text-[10px] text-slate-400 font-normal">TVA {q.vat_rate || 10}%</span>
                  </td>
                  <td className="py-3 px-2">
                    {q.status === "signed" ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-50 text-emerald-700 font-bold rounded-lg text-[10px] border border-emerald-200">
                        <CheckCircle2 size={12} />
                        <span>Signé</span>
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
                      <button
                        onClick={() => handleCopySignLink(q.id)}
                        title="Copier le lien de signature mobile"
                        className="p-2 text-slate-500 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition"
                      >
                        {copiedId === q.id ? (
                          <span className="text-[10px] font-bold text-emerald-600">Lien Copié !</span>
                        ) : (
                          <Copy size={14} />
                        )}
                      </button>
                      <button
                        onClick={() => handleDeleteQuote(q.id, q.quote_number)}
                        title="Supprimer"
                        className="p-2 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Modal Création Rapide Devis */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
          <div className="bg-white rounded-3xl p-6 sm:p-8 max-w-lg w-full shadow-2xl border border-slate-200 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="text-base font-black text-slate-900 flex items-center gap-2">
                <Sparkles size={18} className="text-blue-600" />
                <span>Nouveau Devis Rapide BTP</span>
              </h3>
              <button onClick={() => setShowCreateModal(false)} className="text-slate-400 hover:text-slate-700">
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleCreateQuote} className="space-y-3.5">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[10px] font-bold text-slate-600 uppercase mb-1">Nom du Client *</label>
                  <input
                    type="text"
                    required
                    placeholder="M. Marc Dupont"
                    value={newClientName}
                    onChange={(e) => setNewClientName(e.target.value)}
                    className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-[10px] font-bold text-slate-600 uppercase mb-1">Email Client</label>
                  <input
                    type="email"
                    placeholder="client@gmail.com"
                    value={newClientEmail}
                    onChange={(e) => setNewClientEmail(e.target.value)}
                    className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-600 uppercase mb-1">Adresse du Chantier</label>
                <input
                  type="text"
                  placeholder="12 rue de la République, 75011 Paris"
                  value={newSiteAddress}
                  onChange={(e) => setNewSiteAddress(e.target.value)}
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-600 uppercase mb-1">Désignation des Travaux</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: Remplacement chauffe-eau & raccordements"
                  value={newLineDesc}
                  onChange={(e) => setNewLineDesc(e.target.value)}
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-[10px] font-bold text-slate-600 uppercase mb-1">Quantité</label>
                  <input
                    type="number"
                    min="1"
                    value={newLineQty}
                    onChange={(e) => setNewLineQty(Number(e.target.value))}
                    className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs text-center font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-[10px] font-bold text-slate-600 uppercase mb-1">Prix Unitaire HT (€)</label>
                  <input
                    type="number"
                    min="0"
                    step="10"
                    value={newLinePrice}
                    onChange={(e) => setNewLinePrice(Number(e.target.value))}
                    className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs text-right font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-[10px] font-bold text-slate-600 uppercase mb-1">Taux TVA</label>
                  <select
                    value={newVatRate}
                    onChange={(e) => setNewVatRate(Number(e.target.value))}
                    className="w-full bg-slate-50 border border-slate-200 rounded-xl px-2 py-2 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value={10}>10% (Rénov)</option>
                    <option value={20}>20% (Neuf)</option>
                    <option value={5.5}>5.5% (RGE)</option>
                    <option value={0}>0% (Autoliq)</option>
                  </select>
                </div>
              </div>

              <div className="pt-2 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2.5 bg-slate-100 text-slate-700 font-bold rounded-xl text-xs hover:bg-slate-200 transition"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl text-xs shadow-lg shadow-blue-500/20 transition disabled:opacity-50"
                >
                  {creating ? "Création..." : "Enregistrer le Devis"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
