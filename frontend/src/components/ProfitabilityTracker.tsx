"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";
import {
  TrendingUp, TrendingDown, DollarSign, ShoppingCart, Plus,
  ShieldCheck, AlertTriangle, CheckCircle, FileText, Sparkles, Building2,
  Loader2
} from "lucide-react";
import { API_BASE } from "@/services/api";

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

  const fetchProfitability = async () => {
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
    fetchProfitability();
  }, []);

  const totalRevenue = data?.total_revenue_ht ?? 0;
  const totalExpenses = data?.total_expenses_ht ?? 0;
  const globalMargin = data?.global_margin_ht ?? (totalRevenue - totalExpenses);
  const globalMarginRate = data?.global_margin_rate ?? (totalRevenue > 0 ? (globalMargin / totalRevenue) * 100 : 0);
  const isPositive = globalMargin >= 0;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden mb-8">
      {/* Header */}
      <div className="bg-slate-900 text-white p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="text-[10px] font-bold tracking-widest uppercase px-2 py-0.5 rounded bg-blue-500/20 text-blue-400 border border-blue-500/30">
            Contrôle Financier
          </span>
          <h2 className="text-lg font-bold mt-1 text-slate-100">
            Traqueur de Rentabilité & Achats Fournisseurs
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Marge Réelle vs Devis • Suivi des factures grossistes BTP
          </p>
        </div>
      </div>

      {/* Cartes Métriques */}
      <div className="p-5 grid grid-cols-1 md:grid-cols-3 gap-4 bg-slate-50 border-b border-slate-200">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">CA Facturé HT</div>
          <div className="text-xl font-black text-slate-900 mt-1">
            {totalRevenue.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
          </div>
          <div className="text-[11px] text-slate-400 mt-0.5">Total des factures émises</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Achats Matériaux & Frais</div>
          <div className="text-xl font-black text-rose-600 mt-1">
            -{totalExpenses.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
          </div>
          <div className="text-[11px] text-slate-400 mt-0.5">Fournisseurs & sous-traitance</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Marge Brute Réelle</div>
          <div className="flex items-baseline gap-2 mt-1">
            <span className={`text-xl font-black ${isPositive ? "text-emerald-600" : "text-rose-600"}`}>
              {isPositive ? "+" : ""}{globalMargin.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
            </span>
            <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${
              isPositive ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"
            }`}>
              {globalMarginRate.toFixed(1)}%
            </span>
          </div>
          <div className="text-[11px] text-slate-400 mt-0.5">
            {isPositive ? "Bénéfice net d'exploitation" : "Déficit / Perte d'exploitation"}
          </div>
        </div>
      </div>

      {/* Tableau des chantiers */}
      <div className="p-5">
        <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-3">
          Rentabilité par Chantier / Client
        </h3>

        {loading ? (
          <div className="py-8 flex justify-center items-center text-slate-400 text-xs">
            <Loader2 className="w-5 h-5 animate-spin mr-2 text-blue-500" />
            Chargement des données de rentabilité...
          </div>
        ) : (data?.projects?.length ?? 0) === 0 ? (
          <div className="py-8 text-center text-slate-400 text-xs">
            Aucun chantier facturé pour le moment.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 font-semibold uppercase">
                  <th className="pb-2">Client / Chantier</th>
                  <th className="pb-2 text-right">CA Facturé</th>
                  <th className="pb-2 text-right">Achats Réels</th>
                  <th className="pb-2 text-right">Marge Nette</th>
                  <th className="pb-2 text-center">Taux de Marge</th>
                  <th className="pb-2 text-center">Santé</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data?.projects.map((p) => {
                  const pIsPositive = p.margin_ht >= 0;
                  return (
                    <tr key={p.client_id} className="hover:bg-slate-50">
                      <td className="py-2.5 font-bold text-slate-900">
                        {p.client_name}
                        {p.city && <span className="text-slate-400 font-normal ml-1">({p.city})</span>}
                      </td>
                      <td className="py-2.5 text-right font-semibold text-slate-900">
                        {p.revenue_ht.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                      </td>
                      <td className="py-2.5 text-right text-rose-600 font-semibold">
                        -{p.expenses_ht.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                      </td>
                      <td className={`py-2.5 text-right font-black ${pIsPositive ? "text-emerald-600" : "text-rose-600"}`}>
                        {pIsPositive ? "+" : ""}{p.margin_ht.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                      </td>
                      <td className="py-2.5 text-center font-bold">
                        {p.margin_rate.toFixed(1)}%
                      </td>
                      <td className="py-2.5 text-center">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          p.health === "excellent" ? "bg-emerald-100 text-emerald-800" :
                          p.health === "good" ? "bg-blue-100 text-blue-800" :
                          p.health === "warning" ? "bg-amber-100 text-amber-800" : "bg-rose-100 text-rose-800"
                        }`}>
                          {p.health.toUpperCase()}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}