"use client";

import React, { useState, useEffect } from "react";
import { supabase } from "@/lib/supabaseClient";
import { Calculator, TrendingUp, AlertCircle, FileCheck, Loader2 } from "lucide-react";

interface VatSummaryCardProps {
  tenantId?: string;
}

export default function VatSummaryCard({ tenantId }: VatSummaryCardProps) {
  const [loading, setLoading] = useState(true);
  const [vatData, setVatData] = useState({
    vat20: 0,
    vat10: 0,
    vat55: 0,
    vat0: 0,
    totalVat: 0,
  });

  useEffect(() => {
    async function loadVatSummary() {
      if (!tenantId) {
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        const { data: quotes } = await supabase
          .from("quotes")
          .select("vat_rate, total_ht, total_ttc")
          .eq("tenant_id", tenantId);

        let v20 = 0, v10 = 0, v55 = 0, v0 = 0;

        (quotes || []).forEach((q: any) => {
          const ht = Number(q.total_ht) || 0;
          const rate = Number(q.vat_rate) || 20;
          const tva = (ht * rate) / 100;

          if (rate === 20) v20 += tva;
          else if (rate === 10) v10 += tva;
          else if (rate === 5.5) v55 += tva;
          else if (rate === 0) v0 += ht;
        });

        setVatData({
          vat20: v20,
          vat10: v10,
          vat55: v55,
          vat0: v0,
          totalVat: v20 + v10 + v55,
        });
      } catch (err) {
        console.error("Erreur calcul TVA:", err);
      } finally {
        setLoading(false);
      }
    }

    loadVatSummary();
  }, [tenantId]);

  return (
    <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <Calculator size={18} className="text-blue-600" />
          <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">Ventilation TVA BTP</h3>
        </div>
        <span className="text-[10px] font-bold text-emerald-600 bg-emerald-50 px-2.5 py-1 rounded-lg">
          Déclaratif 2027
        </span>
      </div>

      {loading ? (
        <div className="py-6 text-center text-slate-400 text-xs flex items-center justify-center gap-2">
          <Loader2 size={14} className="animate-spin text-blue-600" />
          <span>Calcul de la TVA...</span>
        </div>
      ) : (
        <div className="space-y-2.5 text-xs">
          <div className="flex justify-between items-center text-slate-600">
            <span>Taux 20% (Neuf / Standard) :</span>
            <span className="font-bold text-slate-900">{vatData.vat20.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €</span>
          </div>
          <div className="flex justify-between items-center text-slate-600">
            <span>Taux 10% (Rénovation BTP) :</span>
            <span className="font-bold text-slate-900">{vatData.vat10.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €</span>
          </div>
          <div className="flex justify-between items-center text-slate-600">
            <span>Taux 5.5% (Énergétique RGE) :</span>
            <span className="font-bold text-slate-900">{vatData.vat55.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €</span>
          </div>
          <div className="flex justify-between items-center text-slate-600">
            <span>Taux 0% (Autoliquidation) :</span>
            <span className="font-bold text-slate-900">{vatData.vat0.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} € HT</span>
          </div>

          <div className="pt-3 border-t border-slate-100 flex justify-between items-center font-black text-slate-900 text-sm">
            <span>Total TVA Collectée :</span>
            <span className="text-blue-600">{vatData.totalVat.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €</span>
          </div>
        </div>
      )}
    </div>
  );
}
