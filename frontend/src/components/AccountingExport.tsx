"use client";

import React, { useState } from "react";
import { supabase } from "@/lib/supabaseClient";
import { Download, FileSpreadsheet, ShieldCheck, Loader2 } from "lucide-react";

interface AccountingExportProps {
  tenantId?: string;
  refreshTrigger?: number;
}

export default function AccountingExport({ tenantId }: AccountingExportProps) {
  const [exporting, setExporting] = useState(false);

  const handleExportCSV = async () => {
    if (!tenantId) return;

    try {
      setExporting(true);
      const { data: invoices } = await supabase
        .from("invoices")
        .select("invoice_number, created_at, total_ht, total_tva, total_ttc, status, clients(name)")
        .eq("tenant_id", tenantId)
        .order("created_at", { ascending: false });

      if (!invoices || invoices.length === 0) {
        alert("Aucune facture à exporter.");
        return;
      }

      // Générer le CSV
      const headers = "Numero;Date;Client;Montant HT;TVA;Montant TTC;Statut\n";
      const rows = invoices.map((inv: any) => {
        const clientName = (inv.clients?.name || "").replace(/;/g, " ");
        const date = new Date(inv.created_at).toLocaleDateString("fr-FR");
        return `${inv.invoice_number};${date};${clientName};${inv.total_ht};${inv.total_tva};${inv.total_ttc};${inv.status}`;
      }).join("\n");

      const blob = new Blob([headers + rows], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `Export_Comptable_BTP_${new Date().getFullYear()}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err) {
      console.error("Erreur export comptable:", err);
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <FileSpreadsheet size={18} className="text-emerald-600" />
          <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">Export Expert-Comptable</h3>
        </div>
      </div>

      <p className="text-xs text-slate-500 leading-relaxed">
        Exportez l'ensemble de vos écritures de ventes (Journal des Ventes, TVA collectée) pour votre expert-comptable.
      </p>

      <button
        onClick={handleExportCSV}
        disabled={exporting}
        className="w-full py-3 bg-slate-900 hover:bg-slate-800 text-white rounded-xl text-xs font-bold transition flex items-center justify-center gap-2 shadow-lg shadow-slate-900/10 disabled:opacity-50"
      >
        {exporting ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
        <span>{exporting ? "Génération..." : "Exporter le Journal des Ventes (CSV)"}</span>
      </button>
    </div>
  );
}
