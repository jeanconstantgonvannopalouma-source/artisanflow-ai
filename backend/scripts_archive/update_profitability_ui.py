import os

comp_path = os.path.join("..", "frontend", "src", "components", "ProfitabilityTracker.tsx")

code = '''"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";
import {
  TrendingUp, TrendingDown, DollarSign, ShoppingCart, Plus,
  ShieldCheck, AlertTriangle, CheckCircle, FileText, Sparkles, Building2
} from "lucide-react";

const API_BASE = "http://127.0.0.1:8000/api/v1";
const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface ProjectMargin {
  client_id: string;
  client_name: string;
  city: string;
  revenue_ht: number;
  expenses_ht: number;
  margin_ht: number;
  margin_rate: number;
  expense_count: number;
  health: "excellent" | "good" | "warning" | "critical";
}

interface RecentExpense {
  id: string;
  supplier_name: string;
  category: string;
  description: string;
  client_name: string;
  amount_ht: number;
  amount_ttc: number;
  created_at: string;
}

interface ProfitabilityData {
  total_revenue_ht: number;
  total_expenses_ht: number;
  global_margin_ht: number;
  global_margin_rate: number;
  projects: ProjectMargin[];
  recent_expenses: RecentExpense[];
}

export default function ProfitabilityTracker() {
  const [data, setData] = useState<ProfitabilityData | null>(null);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [supplier, setSupplier] = useState("Point.P");
  const [amountHt, setAmountHt] = useState("");
  const [category, setCategory] = useState("Matériaux");
  const [description, setDescription] = useState("");
  const [selectedClientId, setSelectedClientId] = useState("");
  const [quickScanText, setQuickScanText] = useState("");
  const [scanning, setScanning] = useState(false);

  const fetchData = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`${API_BASE}/profitability/`, {
        params: { tenant_id: TENANT_ID }
      });
      setData(res.data);
    } catch (err) {
      console.error("Erreur chargement rentabilité", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleQuickScan = async () => {
    if (!quickScanText.trim()) return;
    try {
      setScanning(true);
      const res = await axios.post(`${API_BASE}/profitability/scan-invoice`, {
        raw_text: quickScanText
      });
      setSupplier(res.data.supplier_name);
      setAmountHt(res.data.estimated_total_ht.toString());
      setDescription(res.data.description);
    } catch (err) {
      alert("Erreur analyse scan");
    } finally {
      setScanning(false);
    }
  };

  const handleSubmitExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!amountHt || isNaN(parseFloat(amountHt))) return;

    try {
      await axios.post(`${API_BASE}/profitability/expense?tenant_id=${TENANT_ID}`, {
        tenant_id: TENANT_ID,
        client_id: selectedClientId || null,
        supplier_name: supplier,
        category: category,
        description: description,
        amount_ht: parseFloat(amountHt),
        vat_rate: 20.0
      });
      setShowModal(false);
      setAmountHt("");
      setDescription("");
      setQuickScanText("");
      fetchData();
      alert("Facture fournisseur comptabilisée avec succès !");
    } catch (err) {
      alert("Erreur lors de l'enregistrement de la dépense");
    }
  };

  if (loading && !data) {
    return (
      <div className="bg-white rounded-2xl p-6 border border-slate-200 animate-pulse text-center text-slate-400">
        Calcul des marges réelles et analyse des coûts...
      </div>
    );
  }

  const globalMarginRate = data?.global_margin_rate ?? 0;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
      {/* Header */}
      <div className="bg-slate-900 text-white p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="bg-emerald-500 text-slate-950 text-[10px] font-black px-2 py-0.5 rounded uppercase tracking-wider">
              Contrôle Financier
            </span>
            <span className="text-slate-400 text-xs">Marge Réelle vs Devis</span>
          </div>
          <h2 className="text-lg font-bold text-white mt-1">
            Traqueur de Rentabilité & Achats Fournisseurs
          </h2>
        </div>

        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white font-semibold text-xs px-3.5 py-2.5 rounded-xl shadow-sm transition self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          + Enregistrer Achat Grossiste
        </button>
      </div>

      {/* KPI Global Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 p-5 bg-slate-50 border-b border-slate-200">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">CA Facturé HT</div>
          <div className="text-xl font-black text-slate-900 mt-1">
            {(data?.total_revenue_ht ?? 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
          </div>
          <div className="text-[11px] text-slate-400 mt-0.5">Total des factures émises</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Achats Matériaux & Frais</div>
          <div className="text-xl font-black text-rose-600 mt-1">
            -{(data?.total_expenses_ht ?? 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
          </div>
          <div className="text-[11px] text-slate-400 mt-0.5">Fournisseurs & sous-traitance</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Marge Brute Réelle</div>
          <div className="flex items-baseline gap-2 mt-1">
            <span className="text-xl font-black text-emerald-600">
              +{(data?.global_margin_ht ?? 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
            </span>
            <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
              {globalMarginRate.toFixed(1)}%
            </span>
          </div>
          <div className="text-[11px] text-emerald-600 font-medium mt-0.5">Bénéfice net d'exploitation</div>
        </div>
      </div>

      {/* Projects Margins Table */}
      <div className="p-5">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-3">
          Rentabilité par Chantier / Client
        </h3>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-600">
            <thead className="bg-slate-100 text-slate-500 uppercase font-semibold border-b border-slate-200">
              <tr>
                <th className="py-2.5 px-3">Client / Chantier</th>
                <th className="py-2.5 px-3 text-right">CA Facturé</th>
                <th className="py-2.5 px-3 text-right">Achats Réels</th>
                <th className="py-2.5 px-3 text-right">Marge Nette</th>
                <th className="py-2.5 px-3 text-center">Taux de Marge</th>
                <th className="py-2.5 px-3 text-center">Santé</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data?.projects.map((proj) => (
                <tr key={proj.client_id} className="hover:bg-slate-50 transition">
                  <td className="py-3 px-3 font-semibold text-slate-900">
                    <div>{proj.client_name}</div>
                    {proj.city && <div className="text-[11px] text-slate-400 font-normal">{proj.city}</div>}
                  </td>
                  <td className="py-3 px-3 text-right font-medium text-slate-800">
                    {proj.revenue_ht.toFixed(2)} €
                  </td>
                  <td className="py-3 px-3 text-right text-rose-600 font-medium">
                    {proj.expenses_ht > 0 ? `-${proj.expenses_ht.toFixed(2)} €` : "0.00 €"}
                  </td>
                  <td className="py-3 px-3 text-right font-bold text-emerald-600">
                    +{proj.margin_ht.toFixed(2)} €
                  </td>
                  <td className="py-3 px-3 text-center font-bold text-slate-800">
                    {proj.margin_rate.toFixed(1)}%
                  </td>
                  <td className="py-3 px-3 text-center">
                    {proj.health === "excellent" && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">
                        <CheckCircle className="w-3 h-3" /> Excellente
                      </span>
                    )}
                    {proj.health === "good" && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-100 text-blue-800">
                        Normale
                      </span>
                    )}
                    {proj.health === "warning" && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800">
                        <AlertTriangle className="w-3 h-3" /> Serrée
                      </span>
                    )}
                    {proj.health === "critical" && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-800">
                        Dépassement
                      </span>
                    )}
                  </td>
                </tr>
              ))}

              {(!data?.projects || data.projects.length === 0) && (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-400">
                    Aucun chantier facturé pour le moment.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* MODAL AJOUT ACHAT FOURNISSEUR */}
      {showModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-xs z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl animate-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <ShoppingCart className="w-5 h-5 text-blue-600" />
                Enregistrer Achat / Facture Fournisseur
              </h3>
              <button
                onClick={() => setShowModal(false)}
                className="text-slate-400 hover:text-slate-600 text-lg font-bold"
              >
                ✕
              </button>
            </div>

            {/* Quick OCR / AI paste zone */}
            <div className="bg-blue-50 border border-blue-200 rounded-xl p-3 mb-4">
              <div className="flex items-center gap-1.5 text-xs font-bold text-blue-900 mb-1">
                <Sparkles className="w-3.5 h-3.5 text-blue-600" />
                Scan Rapide ou Collage Ticket (Point.P, Rexel, Cedeo...)
              </div>
              <textarea
                placeholder="Collez ici le texte du ticket ou bon de livraison..."
                rows={2}
                value={quickScanText}
                onChange={(e) => setQuickScanText(e.target.value)}
                className="w-full text-xs p-2 bg-white border border-blue-200 rounded-lg text-slate-800 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
              <button
                type="button"
                onClick={handleQuickScan}
                disabled={scanning || !quickScanText.trim()}
                className="mt-1.5 px-3 py-1 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded text-xs font-semibold shadow-xs"
              >
                {scanning ? "Analyse en cours..." : "Extraire les montants"}
              </button>
            </div>

            <form onSubmit={handleSubmitExpense} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-semibold text-slate-600">Fournisseur / Grossiste</label>
                  <select
                    value={supplier}
                    onChange={(e) => setSupplier(e.target.value)}
                    className="w-full px-3 py-2 border rounded-lg text-xs mt-1 bg-white font-medium"
                  >
                    <option value="Point.P">Point.P</option>
                    <option value="Cedeo">Cedeo</option>
                    <option value="Rexel">Rexel</option>
                    <option value="Wurth">Wurth</option>
                    <option value="Brossette">Brossette</option>
                    <option value="Aubade">Aubade</option>
                    <option value="Sonepar">Sonepar</option>
                    <option value="Leroy Merlin">Leroy Merlin</option>
                    <option value="Autre">Autre Fournisseur</option>
                  </select>
                </div>

                <div>
                  <label className="text-xs font-semibold text-slate-600">Montant HT (€)</label>
                  <input
                    type="number"
                    step="0.01"
                    required
                    placeholder="Ex: 145.80"
                    value={amountHt}
                    onChange={(e) => setAmountHt(e.target.value)}
                    className="w-full px-3 py-2 border rounded-lg text-xs mt-1 font-bold text-slate-900"
                  />
                </div>
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-600">Rattacher au Client / Chantier (Optionnel)</label>
                <select
                  value={selectedClientId}
                  onChange={(e) => setSelectedClientId(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg text-xs mt-1 bg-white"
                >
                  <option value="">Frais généraux (Non affecté à un client)</option>
                  {data?.projects.map((p) => (
                    <option key={p.client_id} value={p.client_id}>
                      {p.client_name} ({p.city || "Sans ville"})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-600">Description / Matériaux achetés</label>
                <input
                  type="text"
                  placeholder="Ex: Raccords cuivre 14, tube PER, disjoncteurs..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg text-xs mt-1"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 border rounded-lg text-xs font-medium text-slate-600 hover:bg-slate-100"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold shadow-xs"
                >
                  Valider la Dépense
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
'''

with open(comp_path, "w", encoding="utf-8") as f:
    f.write(code)

print("ProfitabilityTracker.tsx mis a jour avec succes !")
