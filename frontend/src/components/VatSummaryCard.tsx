"use client";
import React, { useEffect, useState } from "react";
import { ReceiptEuro, PieChart, ShieldCheck } from "lucide-react";
import { api } from "@/services/api";

interface VatData {
  "20.0"?: { ht: number; tva: number; ttc: number };
  "10.0"?: { ht: number; tva: number; ttc: number };
  "5.5"?: { ht: number; tva: number; ttc: number };
  total_tva_collectee?: number;
  total_ht?: number;
  total_ttc?: number;
  [key: string]: any;
}

interface VatSummaryProps {
  vatData?: VatData | null;
  tenantId?: string;
  refreshTrigger?: number;
}

export function VatSummaryCard({
  vatData: propVatData,
  tenantId = "1f6bab05-2753-49da-a452-1c4ee6ea9a88",
  refreshTrigger = 0,
}: VatSummaryProps = {}) {
  const [internalVat, setInternalVat] = useState<VatData | null>(null);

  useEffect(() => {
    if (!propVatData) {
      api.get(`/accounting/vat-summary?tenant_id=${tenantId}`)
        .then((res) => setInternalVat(res.data))
        .catch((err) => console.error("Erreur TVA summary:", err));
    }
  }, [propVatData, tenantId, refreshTrigger]);

  const vatData = propVatData || internalVat;
  if (!vatData) return null;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center space-x-2">
          <div className="p-2 bg-emerald-50 text-emerald-600 rounded-lg">
            <ReceiptEuro className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
              Synthèse Fiscale & TVA Collectée
            </h3>
            <p className="text-[11px] text-slate-500">Ventilation pour déclaration de TVA (CA3 / CA12)</p>
          </div>
        </div>
        <div className="text-right">
          <span className="text-[11px] text-slate-500 block">Total TVA Collectée</span>
          <span className="text-base font-black text-emerald-600">
            {(vatData.total_tva_collectee || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
          </span>
        </div>
      </div>
      <div className="grid grid-cols-3 gap-2 pt-2 border-t border-slate-100 text-xs">
        <div className="bg-slate-50 p-2.5 rounded-xl border border-slate-100">
          <div className="font-bold text-slate-700">Taux 20.0% (Standard)</div>
          <div className="text-slate-500 text-[11px] mt-0.5">
            HT : {(vatData["20.0"]?.ht || 0).toFixed(2)} € | TVA :{" "}
            <strong className="text-slate-800">{(vatData["20.0"]?.tva || 0).toFixed(2)} €</strong>
          </div>
        </div>
        <div className="bg-slate-50 p-2.5 rounded-xl border border-slate-100">
          <div className="font-bold text-blue-700">Taux 10.0% (Rénovation)</div>
          <div className="text-slate-500 text-[11px] mt-0.5">
            HT : {(vatData["10.0"]?.ht || 0).toFixed(2)} € | TVA :{" "}
            <strong className="text-slate-800">{(vatData["10.0"]?.tva || 0).toFixed(2)} €</strong>
          </div>
        </div>
        <div className="bg-slate-50 p-2.5 rounded-xl border border-slate-100">
          <div className="font-bold text-emerald-700">Taux 5.5% (Éco-Énergie)</div>
          <div className="text-slate-500 text-[11px] mt-0.5">
            HT : {(vatData["5.5"]?.ht || 0).toFixed(2)} € | TVA :{" "}
            <strong className="text-slate-800">{(vatData["5.5"]?.tva || 0).toFixed(2)} €</strong>
          </div>
        </div>
      </div>
    </div>
  );
}
export default VatSummaryCard;