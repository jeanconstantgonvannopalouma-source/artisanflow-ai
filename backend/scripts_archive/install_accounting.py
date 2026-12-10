import os

backend_dir = os.getcwd()
frontend_dir = os.path.abspath(os.path.join(backend_dir, "..", "frontend"))
if not os.path.exists(frontend_dir):
    frontend_dir = os.path.abspath(os.path.join(backend_dir, "frontend"))

accounting_comp_path = os.path.join(frontend_dir, "src", "components", "AccountingExport.tsx")
page_path = os.path.join(frontend_dir, "src", "app", "page.tsx")

# 1. Création de AccountingExport.tsx
accounting_content = """
import React, { useState, useEffect } from 'react';
import { Download, FileSpreadsheet, Calculator, Check, ArrowUpRight } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface VatSummary {
  total_ht: number;
  total_tva: number;
  total_ttc: number;
  by_rate?: { [key: string]: number };
}

export default function AccountingExport() {
  const [summary, setSummary] = useState<VatSummary | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [downloaded, setDownloaded] = useState(false);

  const fetchVatSummary = async () => {
    try {
      const res = await axios.get(`${API_BASE}/accounting/vat-summary?tenant_id=${TENANT_ID}`);
      setSummary(res.data);
    } catch (e) {
      console.error("Erreur chargement synthese TVA:", e);
    }
  };

  useEffect(() => {
    fetchVatSummary();
    const handleRefresh = () => fetchVatSummary();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const handleDownloadCsv = async () => {
    setDownloading(true);
    try {
      const response = await axios.get(`${API_BASE}/accounting/export-csv?tenant_id=${TENANT_ID}`, {
        responseType: 'blob',
      });
      
      const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8;' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `journal_ventes_pcg_${new Date().toISOString().slice(0,7)}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      
      setDownloaded(true);
      setTimeout(() => setDownloaded(false), 3000);
    } catch (e) {
      console.error("Erreur telechargement export comptable:", e);
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-indigo-950 rounded-2xl p-6 text-white shadow-lg mb-8">
      <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
        
        {/* Infos & Explications */}
        <div className="space-y-2 max-w-xl">
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-1 bg-indigo-500/30 text-indigo-300 border border-indigo-400/30 rounded-md text-xs font-bold tracking-wide uppercase">
              Plan Comptable Général (PCG)
            </span>
            <span className="text-xs text-slate-400 font-mono">Comptes 411 / 706 / 445710</span>
          </div>
          <h2 className="text-xl font-bold tracking-tight">
            Export Expert-Comptable & Déclaration TVA
          </h2>
          <p className="text-sm text-slate-300 leading-relaxed">
            Téléchargez votre journal des écritures de ventes au format comptable français et visualisez votre TVA collectée en temps réel.
          </p>
        </div>

        {/* Chiffres Clés TVA & Bouton */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-4 w-full lg:w-auto">
          {summary && (
            <div className="bg-white/10 backdrop-blur-md rounded-xl p-3 px-5 border border-white/10 flex items-center gap-6">
              <div>
                <div className="text-[11px] text-slate-400 uppercase font-semibold">TVA Collectée</div>
                <div className="text-lg font-bold text-emerald-400">
                  {(summary.total_tva || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                </div>
              </div>
              <div className="w-px h-8 bg-white/10"></div>
              <div>
                <div className="text-[11px] text-slate-400 uppercase font-semibold">Total Facturé HT</div>
                <div className="text-lg font-bold text-white">
                  {(summary.total_ht || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                </div>
              </div>
            </div>
          )}

          <button
            onClick={handleDownloadCsv}
            disabled={downloading}
            className={`px-5 py-3.5 rounded-xl font-bold text-sm transition-all flex items-center justify-center gap-2.5 shadow-md ${
              downloaded
                ? 'bg-emerald-600 text-white'
                : 'bg-indigo-600 hover:bg-indigo-500 text-white active:scale-95'
            }`}
          >
            {downloaded ? (
              <>
                <Check size={18} />
                Export Téléchargé !
              </>
            ) : (
              <>
                <FileSpreadsheet size={18} />
                {downloading ? 'Génération...' : 'Exporter le Journal (CSV)'}
              </>
            )}
          </button>
        </div>

      </div>
    </div>
  );
}
"""

with open(accounting_comp_path, "w", encoding="utf-8") as f:
    f.write(accounting_content.strip())
print(f"OK: Composant cree : {accounting_comp_path}")

# 2. Insertion dans page.tsx juste avant les MetricCards
if os.path.exists(page_path):
    with open(page_path, "r", encoding="utf-8") as f:
        page_code = f.read()

    if "AccountingExport" not in page_code:
        # Import
        if "from '@/components/RemindersList';" in page_code:
            page_code = page_code.replace("from '@/components/RemindersList';", "from '@/components/RemindersList';\nimport AccountingExport from '@/components/AccountingExport';")
        elif "from '../components/RemindersList';" in page_code:
            page_code = page_code.replace("from '../components/RemindersList';", "from '../components/RemindersList';\nimport AccountingExport from '../components/AccountingExport';")
        else:
            page_code = "import AccountingExport from '@/components/AccountingExport';\n" + page_code

        # Placement en haut avant <MetricCards />
        if "<MetricCards />" in page_code:
            page_code = page_code.replace("<MetricCards />", "<AccountingExport />\n\n          <MetricCards />")
        elif "<MetricCards" in page_code:
            idx = page_code.find("<MetricCards")
            page_code = page_code[:idx] + "<AccountingExport />\n\n          " + page_code[idx:]

        with open(page_path, "w", encoding="utf-8") as f:
            f.write(page_code)
        print(f"OK: AccountingExport insere dans {page_path}")
    else:
        print("AccountingExport etait deja reference.")
