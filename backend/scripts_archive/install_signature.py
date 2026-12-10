import os
from sqlalchemy import text

# 1. Ajout de la route /quotes/{id}/sign dans le backend
quotes_router_path = os.path.join("app", "routers", "quotes.py")
if os.path.exists(quotes_router_path):
    with open(quotes_router_path, "r", encoding="utf-8") as f:
        router_code = f.read()

    if "/sign" not in router_code:
        sign_endpoint = """
@router.post("/{quote_id}/sign")
def sign_quote(quote_id: str, db: Session = Depends(get_db)):
    sql = text(\"\"\"
        UPDATE quotes 
        SET status = 'accepted'
        WHERE id = :quote_id
        RETURNING id, quote_number, status
    \"\"\")
    res = db.execute(sql, {"quote_id": quote_id}).fetchone()
    db.commit()
    if not res:
        raise HTTPException(status_code=404, detail="Devis non trouve")
    return {"status": "success", "message": "Devis signe et accepte avec succes", "quote_id": str(res[0])}
"""
        router_code = router_code.strip() + "\n" + sign_endpoint
        with open(quotes_router_path, "w", encoding="utf-8") as f:
            f.write(router_code)
        print(f"OK: Route /quotes/{quote_id}/sign ajoutee dans {quotes_router_path}")
    else:
        print("Route sign deja presente dans quotes.py")

# 2. Mise à jour de QuotesTable.tsx avec le module de Signature Tactile Canvas
frontend_dir = os.path.abspath(os.path.join(os.getcwd(), "..", "frontend"))
if not os.path.exists(frontend_dir):
    frontend_dir = os.path.abspath(os.path.join(os.getcwd(), "frontend"))

quotes_comp_path = os.path.join(frontend_dir, "src", "components", "QuotesTable.tsx")

quotes_full_content = """
import React, { useState, useEffect, useRef } from 'react';
import { FileSpreadsheet, Download, ArrowRight, Loader2, MessageCircle, PenTool, CheckCircle, X, RotateCcw } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface Quote {
  id: string;
  quote_number?: string;
  client_name?: string;
  client_phone?: string;
  total_ht?: number;
  total_ttc?: number;
  status: string;
}

const getWhatsAppLink = (phone: string | undefined, text: string) => {
  let cleanPhone = (phone || "").replace(/[^0-9]/g, "");
  if (cleanPhone.startsWith("0")) cleanPhone = "33" + cleanPhone.substring(1);
  const encoded = encodeURIComponent(text);
  return cleanPhone ? `https://wa.me/${cleanPhone}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
};

export default function QuotesTable() {
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [convertingId, setConvertingId] = useState<string | null>(null);

  // State pour la modal de signature
  const [signingQuote, setSigningQuote] = useState<Quote | null>(null);
  const [isSigning, setIsSigning] = useState(false);
  const [hasDrawn, setHasDrawn] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const fetchQuotes = async () => {
    try {
      const res = await axios.get(`${API_BASE}/quotes/?tenant_id=${TENANT_ID}`);
      const list = Array.isArray(res.data) ? res.data : (res.data.items || []);
      setQuotes(list);
    } catch (e) {
      console.error("Erreur chargement devis:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuotes();
    const handleRefresh = () => fetchQuotes();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  // --- LOGIQUE CANVAS DE SIGNATURE (Tactile & Souris) ---
  const [drawing, setDrawing] = useState(false);

  const startDrawing = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    setDrawing(true);
    setHasDrawn(true);
    const rect = canvas.getBoundingClientRect();
    const x = 'touches' in e ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = 'touches' in e ? e.touches[0].clientY - rect.top : e.clientY - rect.top;

    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineWidth = 2.5;
    ctx.lineCap = 'round';
    ctx.strokeStyle = '#1e293b'; // slate-800
  };

  const draw = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    if (!drawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const rect = canvas.getBoundingClientRect();
    const x = 'touches' in e ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = 'touches' in e ? e.touches[0].clientY - rect.top : e.clientY - rect.top;

    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const stopDrawing = () => {
    setDrawing(false);
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setHasDrawn(false);
  };

  const handleValidateSignature = async () => {
    if (!signingQuote) return;
    setIsSigning(true);
    try {
      await axios.post(`${API_BASE}/quotes/${signingQuote.id}/sign`);
      setSigningQuote(null);
      fetchQuotes();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur signature devis:", e);
    } finally {
      setIsSigning(false);
    }
  };

  const handleDownloadPdf = async (id: string, number?: string) => {
    setDownloadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/quotes/${id}/pdf`, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `Devis_${number || id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur telechargement PDF devis:", e);
    } finally {
      setDownloadingId(null);
    }
  };

  const handleConvertToInvoice = async (id: string) => {
    setConvertingId(id);
    try {
      await axios.post(`${API_BASE}/quotes/${id}/convert-to-invoice`);
      fetchQuotes();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur conversion devis:", e);
    } finally {
      setConvertingId(null);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse">
        <div className="h-6 bg-slate-200 rounded w-1/4 mb-4"></div>
        <div className="h-12 bg-slate-100 rounded"></div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
      <div className="p-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-indigo-100 text-indigo-700 rounded-lg">
            <FileSpreadsheet size={22} />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">Devis & Propositions</h3>
            <p className="text-xs text-slate-500">Signature tactile sur écran, envoi WhatsApp et conversion en facture</p>
          </div>
        </div>
        <span className="px-3 py-1 bg-indigo-50 text-indigo-700 font-bold text-xs rounded-full border border-indigo-200">
          {quotes.length} devis
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-400 bg-slate-50/30">
              <th className="py-3.5 px-6">N° Devis</th>
              <th className="py-3.5 px-6">Client</th>
              <th className="py-3.5 px-6 text-right">Montant TTC</th>
              <th className="py-3.5 px-6 text-center">Statut</th>
              <th className="py-3.5 px-6 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {quotes.map((q) => {
              const num = q.quote_number || "DEV-2025";
              const isAccepted = q.status?.toLowerCase() === 'accepted' || q.status?.toLowerCase() === 'accepté';
              const amount = (q.total_ttc || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 });
              const waText = `Bonjour ${q.client_name || ''},\\n\\nMarc Plomberie SARL vous transmet votre devis n° ${num} d'un montant de ${amount} € TTC pour vos travaux.\\n\\nN'hésitez pas pour toute question ou pour valider l'intervention.`;

              return (
                <tr key={q.id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-4 px-6 font-mono font-bold text-slate-900">{num}</td>
                  <td className="py-4 px-6 font-medium text-slate-800">{q.client_name || "Client"}</td>
                  <td className="py-4 px-6 text-right font-bold text-slate-900">{amount} €</td>
                  <td className="py-4 px-6 text-center">
                    <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold ${
                      isAccepted
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : 'bg-indigo-50 text-indigo-700 border border-indigo-200'
                    }`}>
                      {isAccepted ? <CheckCircle size={12} /> : null}
                      {isAccepted ? 'Signé & Accepté' : 'En attente'}
                    </span>
                  </td>
                  <td className="py-4 px-6 text-right">
                    <div className="flex items-center justify-end gap-2">
                      {!isAccepted ? (
                        <button
                          onClick={() => setSigningQuote(q)}
                          className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 shadow-sm active:scale-95"
                          title="Faire signer le client au doigt sur l'écran"
                        >
                          <PenTool size={13} />
                          Faire Signer
                        </button>
                      ) : (
                        <button
                          onClick={() => handleConvertToInvoice(q.id)}
                          disabled={convertingId === q.id}
                          className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                          title="Chantier terminé : Transformer en Facture à payer"
                        >
                          {convertingId === q.id ? <Loader2 size={13} className="animate-spin" /> : <ArrowRight size={13} />}
                          Facturer
                        </button>
                      )}

                      <a
                        href={getWhatsAppLink(q.client_phone, waText)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-3 py-1.5 bg-emerald-500 hover:bg-emerald-600 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                        title="Partager le devis par WhatsApp"
                      >
                        <MessageCircle size={14} />
                        WhatsApp
                      </a>

                      <button
                        onClick={() => handleDownloadPdf(q.id, num)}
                        disabled={downloadingId === q.id}
                        className="px-3 py-1.5 bg-slate-100 hover:bg-indigo-50 hover:text-indigo-600 text-slate-700 rounded-lg text-xs font-semibold transition-all flex items-center gap-1 border border-slate-200"
                        title="Télécharger le PDF légal"
                      >
                        {downloadingId === q.id ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}
                        PDF
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* --- MODAL DE SIGNATURE SUR ÉCRAN (SIGN-ON-GLASS) --- */}
      {signingQuote && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 z-50 animate-in fade-in duration-200">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-100">
            <div className="flex items-start justify-between mb-4">
              <div>
                <span className="text-[11px] font-bold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-full border border-indigo-200 uppercase tracking-wide">
                  Signature Électronique sur Place
                </span>
                <h4 className="text-xl font-bold text-slate-900 mt-1">
                  Validation du Devis #{signingQuote.quote_number || 'DEV'}
                </h4>
                <p className="text-xs text-slate-500">
                  Client : <span className="font-semibold text-slate-700">{signingQuote.client_name}</span> — Montant : <span className="font-bold text-slate-900">{(signingQuote.total_ttc || 0).toLocaleString('fr-FR')} € TTC</span>
                </p>
              </div>
              <button onClick={() => setSigningQuote(null)} className="text-slate-400 hover:text-slate-700 p-1">
                <X size={20} />
              </button>
            </div>

            <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs text-amber-800 mb-4 font-medium">
              « Bon pour accord avant exécution des travaux. Lu et approuvé. » (Art. 1128 du Code civil)
            </div>

            {/* Zone de Dessin (Canvas) */}
            <div className="border-2 border-dashed border-slate-300 rounded-xl overflow-hidden bg-slate-50/50 relative">
              <canvas
                ref={canvasRef}
                width={460}
                height={180}
                className="w-full h-44 cursor-crosshair touch-none"
                onMouseDown={startDrawing}
                onMouseMove={draw}
                onMouseUp={stopDrawing}
                onMouseLeave={stopDrawing}
                onTouchStart={startDrawing}
                onTouchMove={draw}
                onTouchEnd={stopDrawing}
              />
              {!hasDrawn && (
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none text-slate-400 text-sm">
                  Signez ici avec votre doigt ou la souris
                </div>
              )}
            </div>

            {/* Actions Modal */}
            <div className="flex items-center justify-between mt-5 pt-3 border-t border-slate-100">
              <button
                type="button"
                onClick={clearCanvas}
                className="px-3 py-2 text-xs font-semibold text-slate-600 hover:text-slate-900 flex items-center gap-1.5 rounded-lg border border-slate-200 hover:bg-slate-50"
              >
                <RotateCcw size={14} />
                Effacer
              </button>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setSigningQuote(null)}
                  className="px-4 py-2 text-xs font-bold text-slate-500 hover:text-slate-800"
                >
                  Annuler
                </button>
                <button
                  type="button"
                  onClick={handleValidateSignature}
                  disabled={!hasDrawn || isSigning}
                  className="px-5 py-2.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-xs font-bold rounded-xl transition-all shadow-md flex items-center gap-1.5"
                >
                  {isSigning ? <Loader2 size={14} className="animate-spin" /> : <CheckCircle size={14} />}
                  Valider l'Accord
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
"""

with open(quotes_comp_path, "w", encoding="utf-8") as f:
    f.write(quotes_full_content.strip())
print(f"OK: QuotesTable avec Signature tactile installe : {quotes_comp_path}")
