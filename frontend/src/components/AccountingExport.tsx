'use client';

import React, { useState, useEffect } from 'react';
import { Download, FileSpreadsheet, FileText, Check, ShieldCheck, ReceiptEuro } from 'lucide-react';
import axios from 'axios';
import { API_BASE } from '@/services/api';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface VatSummary {
  total_ht: number;
  total_tva: number;
  total_ttc: number;
  total_paid_ttc?: number;
  total_pending_ttc?: number;
  by_rate?: { [key: string]: number };
}

export default function AccountingExport() {
  const [summary, setSummary] = useState<VatSummary | null>(null);
  const [downloadingFec, setDownloadingFec] = useState(false);
  const [downloadedFec, setDownloadedFec] = useState(false);
  const [downloadingCsv, setDownloadingCsv] = useState(false);
  const [downloadedCsv, setDownloadedCsv] = useState(false);

  const fetchVatSummary = async () => {
    try {
      const res = await axios.get(`${API_BASE}/accounting/vat-summary?tenant_id=${TENANT_ID}`);
      setSummary(res.data);
    } catch (e) {
      console.error("Erreur chargement synthèse TVA:", e);
    }
  };

  useEffect(() => {
    fetchVatSummary();
    const handleRefresh = () => fetchVatSummary();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const handleDownloadFec = async () => {
    setDownloadingFec(true);
    try {
      const response = await axios.get(`${API_BASE}/accounting/export-fec?tenant_id=${TENANT_ID}`, {
        responseType: 'blob',
      });
      const blob = new Blob([response.data], { type: 'text/plain;charset=utf-8;' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `FEC_${new Date().getFullYear()}_DGFiP.txt`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      setDownloadedFec(true);
      setTimeout(() => setDownloadedFec(false), 3000);
    } catch (e) {
      console.error("Erreur téléchargement FEC:", e);
    } finally {
      setDownloadingFec(false);
    }
  };

  const handleDownloadCsv = async () => {
    setDownloadingCsv(true);
    try {
      const response = await axios.get(`${API_BASE}/accounting/export-csv?tenant_id=${TENANT_ID}`, {
        responseType: 'blob',
      });
      const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8;' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `journal_ventes_pcg_${new Date().toISOString().slice(0, 7)}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      setDownloadedCsv(true);
      setTimeout(() => setDownloadedCsv(false), 3000);
    } catch (e) {
      console.error("Erreur téléchargement CSV:", e);
    } finally {
      setDownloadingCsv(false);
    }
  };

  return (
    <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-indigo-950 rounded-2xl p-6 text-white shadow-lg mb-8">
      <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
        {/* Infos & Explications Légales */}
        <div className="space-y-2 max-w-xl">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-1 bg-emerald-500/20 text-emerald-300 border border-emerald-400/30 rounded-md text-[11px] font-bold tracking-wide uppercase flex items-center gap-1">
              <ShieldCheck size={13} /> Conforme DGFiP (Art. A.47 A-1 LPF)
            </span>
            <span className="px-2.5 py-1 bg-indigo-500/30 text-indigo-300 border border-indigo-400/30 rounded-md text-[11px] font-bold tracking-wide uppercase">
              PCG Comptes 411 / 706 / 44571x
            </span>
          </div>
          <h2 className="text-xl font-bold tracking-tight">
            Clôture Fiscale, Export FEC & Journal des Ventes
          </h2>
          <p className="text-xs text-slate-300 leading-relaxed">
            Générez en 1 clic le fichier FEC normé pour votre expert-comptable ou le journal des écritures de ventes compatible Pennylane, Sage, EBP et Excel.
          </p>
        </div>

        {/* Chiffres Clés TVA & Boutons d'exportation */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 w-full lg:w-auto">
          {summary && (
            <div className="bg-white/10 backdrop-blur-md rounded-xl p-3 px-4 border border-white/10 flex items-center justify-around gap-4 text-center sm:text-left">
              <div>
                <div className="text-[10px] text-slate-400 uppercase font-semibold">TVA Collectée</div>
                <div className="text-base font-bold text-emerald-400">
                  {(summary.total_tva || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                </div>
              </div>
              <div className="w-px h-7 bg-white/10"></div>
              <div>
                <div className="text-[10px] text-slate-400 uppercase font-semibold">Total Facturé HT</div>
                <div className="text-base font-bold text-white">
                  {(summary.total_ht || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                </div>
              </div>
            </div>
          )}

          <div className="flex flex-col sm:flex-row gap-2">
            <button
              onClick={handleDownloadFec}
              disabled={downloadingFec}
              className={`px-4 py-3 rounded-xl font-bold text-xs transition-all flex items-center justify-center gap-2 shadow-md ${
                downloadedFec
                  ? 'bg-emerald-600 text-white'
                  : 'bg-emerald-600 hover:bg-emerald-500 text-white active:scale-95'
              }`}
              title="Fichier des Écritures Comptables normé DGFiP (Format .txt tabulé)"
            >
              {downloadedFec ? (
                <>
                  <Check size={16} />
                  FEC Téléchargé !
                </>
              ) : (
                <>
                  <FileText size={16} />
                  {downloadingFec ? 'Génération...' : 'Export FEC Officiel (.txt)'}
                </>
              )}
            </button>

            <button
              onClick={handleDownloadCsv}
              disabled={downloadingCsv}
              className={`px-4 py-3 rounded-xl font-bold text-xs transition-all flex items-center justify-center gap-2 shadow-md ${
                downloadedCsv
                  ? 'bg-blue-600 text-white'
                  : 'bg-indigo-600 hover:bg-indigo-500 text-white active:scale-95'
              }`}
              title="Journal des ventes complet (Format CSV pour Excel / Pennylane / Sage)"
            >
              {downloadedCsv ? (
                <>
                  <Check size={16} />
                  CSV Téléchargé !
                </>
              ) : (
                <>
                  <FileSpreadsheet size={16} />
                  {downloadingCsv ? 'Génération...' : 'Journal Ventes (CSV)'}
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}