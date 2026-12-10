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
    return {"status": "success", "message": "Devis signe", "quote_id": str(res[0])}
"""
        router_code = router_code.strip() + "\n" + sign_endpoint
        with open(quotes_router_path, "w", encoding="utf-8") as f:
            f.write(router_code)
        print(f"OK: Route /sign ajoutee dans {quotes_router_path}")

# 2. Mise à jour de QuotesTable.tsx
current_dir = os.getcwd()
if os.path.basename(current_dir) == "backend":
    frontend_dir = os.path.join("..", "frontend")
else:
    frontend_dir = "frontend"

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

  const [signingQuote, setSigningQuote] = useState<Quote | null>(null);
  const [isSigning, setIsSigning] = useState(false);
  const [hasDrawn, setHasDrawn] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [drawing, setDrawing] = useState(false);

  const fetchQuotes = async () => {
    try {
      const res = await axios.get(`${API_BASE}/quotes/?tenant_id=${TENANT_ID}`);
      const list = Array.isArray(res.data) ? res.data : (res.data.items || []);
      setQuotes(list);
    } catch (e) { console.error(e); } finally { setLoading(false); }
  };

  useEffect(() => {
    fetchQuotes();
    const handleRefresh = () => fetchQuotes();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const startDrawing = (e: any) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    setDrawing(true);
    setHasDrawn(true);
    const rect = canvas.getBoundingClientRect();
    const x = (e.touches ? e.touches[0].clientX : e.clientX) - rect.left;
    const y = (e.touches ? e.touches[0].clientY : e.clientY) - rect.top;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineWidth = 2;
    ctx.lineCap = 'round';
    ctx.strokeStyle = '#000';
  };

  const draw = (e: any) => {
    if (!drawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    const x = (e.touches ? e.touches[0].clientX : e.clientX) - rect.left;
    const y = (e.touches ? e.touches[0].clientY : e.clientY) - rect.top;
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const handleValidateSignature = async () => {
    if (!signingQuote) return;
    setIsSigning(true);
    try {
      await axios.post(`${API_BASE}/quotes/${signingQuote.id}/sign`);
      setSigningQuote(null);
      fetchQuotes();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) { console.error(e); } finally { setIsSigning(false); }
  };

  const handleDownloadPdf = async (id: string, num: string) => {
    setDownloadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/quotes/${id}/pdf`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `Devis_${num}.pdf`);
      document.body.appendChild(link);
      link.click();
    } catch (e) { console.error(e); } finally { setDownloadingId(null); }
  };

  const handleConvertToInvoice = async (id: string) => {
    setConvertingId(id);
    try {
      await axios.post(`${API_BASE}/quotes/${id}/convert-to-invoice`);
      fetchQuotes();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) { console.error(e); } finally { setConvertingId(null); }
  };

  if (loading) return <div className="p-6 animate-pulse bg-white rounded-xl border">Chargement...</div>;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden mt-8">
      <div className="p-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-indigo-100 text-indigo-700 rounded-lg"><FileSpreadsheet size={22} /></div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">Devis & Propositions</h3>
            <p className="text-xs text-slate-500">Signature tactile et conversion en facture</p>
          </div>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b text-xs font-bold uppercase text-slate-400 bg-slate-50/30">
              <th className="py-3.5 px-6">N° Devis</th>
              <th className="py-3.5 px-6">Client</th>
              <th className="py-3.5 px-6 text-right">Montant TTC</th>
              <th className="py-3.5 px-6 text-center">Statut</th>
              <th className="py-3.5 px-6 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {quotes.map((q) => {
              const isAccepted = q.status?.toLowerCase() === 'accepted' || q.status?.toLowerCase() === 'accepté';
              const num = q.quote_number || "DEV";
              const amount = (q.total_ttc || 0).toLocaleString('fr-FR');
              return (
                <tr key={q.id} className="hover:bg-slate-50">
                  <td className="py-4 px-6 font-mono font-bold">{num}</td>
                  <td className="py-4 px-6 font-medium">{q.client_name}</td>
                  <td className="py-4 px-6 text-right font-bold">{amount} €</td>
                  <td className="py-4 px-6 text-center">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${isAccepted ? 'bg-emerald-50 text-emerald-700' : 'bg-indigo-50 text-indigo-700'}`}>
                      {isAccepted ? 'Signé' : 'En attente'}
                    </span>
                  </td>
                  <td className="py-4 px-6 text-right">
                    <div className="flex justify-end gap-2">
                      {!isAccepted ? (
                        <button onClick={() => setSigningQuote(q)} className="px-3 py-1.5 bg-indigo-600 text-white rounded-lg text-xs font-bold flex items-center gap-1"><PenTool size={13}/> Signer</button>
                      ) : (
                        <button onClick={() => handleConvertToInvoice(q.id)} disabled={!!convertingId} className="px-3 py-1.5 bg-blue-600 text-white rounded-lg text-xs font-bold flex items-center gap-1">
                          {convertingId === q.id ? <Loader2 size={13} className="animate-spin"/> : <ArrowRight size={13}/>} Facturer
                        </button>
                      )}
                      <button onClick={() => handleDownloadPdf(q.id, num)} className="px-3 py-1.5 bg-slate-100 rounded-lg text-xs font-semibold"><Download size={13}/></button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {signingQuote && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl">
            <h4 className="text-xl font-bold mb-4">Signature du Devis #{signingQuote.quote_number}</h4>
            <div className="bg-amber-50 p-3 text-xs text-amber-800 mb-4 rounded border border-amber-200">
              « Bon pour accord avant exécution des travaux. Lu et approuvé. »
            </div>
            <div className="border-2 border-dashed rounded-xl bg-slate-50 relative">
              <canvas ref={canvasRef} width={460} height={180} className="w-full h-44 touch-none"
                onMouseDown={startDrawing} onMouseMove={draw} onMouseUp={() => setDrawing(false)}
                onTouchStart={startDrawing} onTouchMove={draw} onTouchEnd={() => setDrawing(false)} />
            </div>
            <div className="flex justify-between mt-6">
              <button onClick={() => {const c=canvasRef.current?.getContext('2d'); c?.clearRect(0,0,460,180); setHasDrawn(false);}} className="text-xs font-bold text-slate-500 underline">Effacer</button>
              <div className="flex gap-3">
                <button onClick={() => setSigningQuote(null)} className="text-xs font-bold text-slate-400">Annuler</button>
                <button onClick={handleValidateSignature} disabled={!hasDrawn || isSigning} className="px-6 py-2 bg-emerald-600 text-white rounded-xl text-xs font-bold">
                  {isSigning ? 'Validation...' : 'Valider la Signature'}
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
print(f"SUCCES : Signature tactile installee dans {quotes_comp_path}")
