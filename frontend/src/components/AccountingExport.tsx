"use client";

import React, { useState, useEffect } from "react";
import {
  Download,
  FileSpreadsheet,
  FileText,
  Check,
  ShieldCheck,
  ReceiptEuro,
  Code2,
  Sparkles,
  Building2,
  TrendingUp
} from "lucide-react";
import axios from "axios";
import { API_BASE } from "@/services/api";

const DEFAULT_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface VatSummary {
  total_ht: number;
  total_tva: number;
  total_ttc: number;
  total_paid_ttc?: number;
  total_pending_ttc?: number;
  vat_20?: number;
  vat_10?: number;
  vat_55?: number;
}

export default function AccountingExport({
  tenantId = DEFAULT_TENANT,
  refreshTrigger = 0
}: {
  tenantId?: string;
  refreshTrigger?: number;
} = {}) {
  const [summary, setSummary] = useState<VatSummary | null>(null);
  const [downloadingFec, setDownloadingFec] = useState(false);
  const [downloadedFec, setDownloadedFec] = useState(false);
  const [downloadingCsv, setDownloadingCsv] = useState(false);
  const [downloadedCsv, setDownloadedCsv] = useState(false);

  const fetchVatSummary = async () => {
    try {
      const res = await axios.get(`${API_BASE}/accounting/vat-summary?tenant_id=${tenantId}`);
      setSummary(res.data);
    } catch (e) {
      console.error("Erreur chargement synthèse TVA :", e);
    }
  };

  useEffect(() => {
    fetchVatSummary();
  }, [tenantId, refreshTrigger]);

  const handleDownloadFec = async () => {
    setDownloadingFec(true);
    try {
      const response = await axios.get(`${API_BASE}/accounting/export-fec?tenant_id=${tenantId}`, {
        responseType: "blob"
      });
      const blob = new Blob([response.data], { type: "text/plain;charset=utf-8;" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `FEC_${new Date().getFullYear()}_DGFiP.txt`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      setDownloadedFec(true);
      setTimeout(() => setDownloadedFec(false), 3000);
    } catch (e) {
      console.error("Erreur téléchargement FEC :", e);
    } finally {
      setDownloadingFec(false);
    }
  };

  const handleDownloadCsv = async () => {
    setDownloadingCsv(true);
    try {
      const response = await axios.get(`${API_BASE}/accounting/export-csv?tenant_id=${tenantId}`, {
        responseType: "blob"
      });
      const blob = new Blob([response.data], { type: "text/csv;charset=utf-8;" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `journal_ventes_pcg_${new Date().toISOString().slice(0, 7)}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      setDownloadedCsv(true);
      setTimeout(() => setDownloadedCsv(false), 3000);
    } catch (e) {
      console.error("Erreur téléchargement CSV :", e);
    } finally {
      setDownloadingCsv(false);
    }
  };

  return (
    <div className="bg-gradient-to-br from-slate-900 via-slate-900 to-indigo-950 border border-slate-800 rounded-2xl p-6 text-white shadow-xl mb-6 backdrop-blur">
      <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
        {/* Infos & Explications Légales */}
        <div className="space-y-2 max-w-xl">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-0.5 bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 rounded-full text-[10px] font-mono font-bold tracking-wide uppercase flex items-center gap-1">
              <ShieldCheck className="w-3.5 h-3.5" /> Conforme DGFiP (Art. A.47 A-1 LPF)
            </span>
            <span className="px-2.5 py-0.5 bg-purple-500/10 text-purple-400 border border-purple-500/30 rounded-full text-[10px] font-mono font-bold tracking-wide uppercase flex items-center gap-1">
              <Code2 className="w-3.5 h-3.5" /> Factur-X 2027 EN 16931
            </span>
            <span className="px-2.5 py-0.5 bg-blue-500/10 text-blue-400 border border-blue-500/30 rounded-full text-[10px] font-mono font-bold tracking-wide uppercase">
              PCG 411 / 706 / 44571x
            </span>
          </div>

          <h2 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-emerald-400" />
            Clôture Fiscale, Export FEC & Journal des Ventes
          </h2>

          <p className="text-xs text-slate-300 leading-relaxed">
            Générez en 1 clic le fichier FEC officiel pour votre expert-comptable ou le journal des écritures de ventes compatible Pennylane, Sage, EBP et Excel.
          </p>
        </div>

        {/* Chiffres Clés TVA & Boutons d'exportation */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 w-full lg:w-auto">
          {summary && (
            <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-3 px-4 flex items-center justify-around gap-4 text-center sm:text-left">
              <div>
                <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">TVA Collectée</div>
                <div className="text-base font-black text-emerald-400">
                  {Number(summary.total_tva || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                </div>
              </div>
              <div className="w-px h-7 bg-slate-800" />
              <div>
                <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Facturé HT</div>
                <div className="text-base font-black text-white">
                  {Number(summary.total_ht || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                </div>
              </div>
            </div>
          )}

          <div className="flex flex-col sm:flex-row gap-2">
            <button
              onClick={handleDownloadFec}
              disabled={downloadingFec}
              className={`px-4 py-2.5 rounded-xl font-bold text-xs transition-all flex items-center justify-center gap-2 shadow-lg ${
                downloadedFec
                  ? "bg-emerald-600 text-white"
                  : "bg-emerald-600 hover:bg-emerald-500 text-white active:scale-95"
              }`}
              title="Fichier des Écritures Comptables normé DGFiP (Format .txt tabulé)"
            >
              {downloadedFec ? (
                <>
                  <Check className="w-4 h-4" />
                  <span>FEC Téléchargé !</span>
                </>
              ) : (
                <>
                  <FileText className="w-4 h-4" />
                  <span>{downloadingFec ? "Génération..." : "Export FEC DGFiP (.txt)"}</span>
                </>
              )}
            </button>

            <button
              onClick={handleDownloadCsv}
              disabled={downloadingCsv}
              className={`px-4 py-2.5 rounded-xl font-bold text-xs transition-all flex items-center justify-center gap-2 shadow-lg ${
                downloadedCsv
                  ? "bg-blue-600 text-white"
                  : "bg-indigo-600 hover:bg-indigo-500 text-white active:scale-95"
              }`}
              title="Journal des ventes complet (Format CSV pour Pennylane / Sage / Excel)"
            >
              {downloadedCsv ? (
                <>
                  <Check className="w-4 h-4" />
                  <span>CSV Téléchargé !</span>
                </>
              ) : (
                <>
                  <FileSpreadsheet className="w-4 h-4" />
                  <span>{downloadingCsv ? "Génération..." : "Journal Ventes (CSV)"}</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
