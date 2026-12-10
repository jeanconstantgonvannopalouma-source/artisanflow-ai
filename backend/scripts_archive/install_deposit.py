import os
from sqlalchemy import text

# 1. Mise à jour du router backend app/routers/quotes.py avec les routes Acompte et Solde
quotes_path = os.path.join("app", "routers", "quotes.py")

content = """
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timedelta
from app.database import get_db
from app.services.pdf_generator import PDFGenerator

router = APIRouter(prefix="/quotes", tags=["quotes"])

@router.get("/")
def get_quotes(tenant_id: str, db: Session = Depends(get_db)):
    sql = text("SELECT * FROM quotes WHERE tenant_id = :tid ORDER BY created_at DESC")
    res = db.execute(sql, {"tid": tenant_id}).mappings().all()
    return list(res)

@router.post("/{quote_id}/generate-deposit")
def generate_deposit_invoice(quote_id: str, percentage: float = 30.0, db: Session = Depends(get_db)):
    try:
        quote = db.execute(text("SELECT * FROM quotes WHERE id::text = :id"), {"id": quote_id}).mappings().first()
        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouve")
        
        q_dict = dict(quote)
        ratio = percentage / 100.0
        
        full_ht = float(q_dict.get("total_ht") or 0.0)
        full_ttc = float(q_dict.get("total_ttc") or full_ht * 1.20)
        
        deposit_ht = round(full_ht * ratio, 2)
        deposit_ttc = round(full_ttc * ratio, 2)
        deposit_tva = round(deposit_ttc - deposit_ht, 2)
        
        ht_cents = int(round(deposit_ht * 100))
        ttc_cents = int(round(deposit_ttc * 100))
        vat_cents = int(round(deposit_tva * 100))
        
        raw_num = str(q_dict.get("quote_number") or datetime.now().strftime("%Y%m%d%H%M"))
        clean_num = raw_num.replace("FAC-", "").replace("DEV-", "")
        inv_num = f"FAC-AC30-{clean_num}"
        
        now = datetime.now()
        due_date = now + timedelta(days=15) # Acompte payable à réception/15j
        
        inv_sql = text('''
            INSERT INTO invoices (
                tenant_id, client_id, client_name, number, invoice_number,
                total_ht, total_tva, total_ttc,
                amount_ht_cents, amount_ttc_cents, vat_amount_cents,
                amount_due_cents, amount_paid_cents, vat_rate,
                status, issue_date, due_date
            )
            VALUES (
                :tid, :cid, :cn, :num, :num,
                :tht, :ttva, :tttc,
                :ht_cents, :ttc_cents, :vat_cents,
                :due_cents, 0, 20.0,
                'pending', :issue, :due
            )
            RETURNING id
        ''')
        
        inv_res = db.execute(inv_sql, {
            "tid": q_dict.get("tenant_id"),
            "cid": q_dict.get("client_id"),
            "cn": q_dict.get("client_name") or "Client",
            "num": inv_num,
            "tht": deposit_ht,
            "ttva": deposit_tva,
            "tttc": deposit_ttc,
            "ht_cents": ht_cents,
            "ttc_cents": ttc_cents,
            "vat_cents": vat_cents,
            "due_cents": ttc_cents,
            "issue": now,
            "due": due_date
        }).fetchone()
        
        db.commit()
        return {
            "status": "success",
            "message": f"Facture d'acompte ({percentage}%) générée avec succès",
            "invoice_id": str(inv_res[0]),
            "invoice_number": inv_num,
            "amount_ttc": deposit_ttc
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{quote_id}/convert-to-invoice")
def convert_quote(quote_id: str, db: Session = Depends(get_db)):
    try:
        quote = db.execute(text("SELECT * FROM quotes WHERE id::text = :id"), {"id": quote_id}).mappings().first()
        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouve")
        
        q_dict = dict(quote)
        total_ht = float(q_dict.get("total_ht") or 0.0)
        total_ttc = float(q_dict.get("total_ttc") or round(total_ht * 1.20, 2))
        total_tva = float(q_dict.get("total_tva") or round(total_ttc - total_ht, 2))
        
        ht_cents = int(round(total_ht * 100))
        ttc_cents = int(round(total_ttc * 100))
        vat_cents = int(round(total_tva * 100))
        
        raw_num = str(q_dict.get("quote_number") or datetime.now().strftime("%Y%m%d%H%M"))
        clean_num = raw_num.replace("FAC-", "").replace("DEV-", "")
        inv_num = f"FAC-SOLDE-{clean_num}"
        
        now = datetime.now()
        due_date = now + timedelta(days=30)
        
        inv_sql = text('''
            INSERT INTO invoices (
                tenant_id, client_id, client_name, number, invoice_number,
                total_ht, total_tva, total_ttc,
                amount_ht_cents, amount_ttc_cents, vat_amount_cents,
                amount_due_cents, amount_paid_cents, vat_rate,
                status, issue_date, due_date
            )
            VALUES (
                :tid, :cid, :cn, :num, :num,
                :tht, :ttva, :tttc,
                :ht_cents, :ttc_cents, :vat_cents,
                :due_cents, 0, 20.0,
                'pending', :issue, :due
            )
            RETURNING id
        ''')
        
        inv_res = db.execute(inv_sql, {
            "tid": q_dict.get("tenant_id"),
            "cid": q_dict.get("client_id"),
            "cn": q_dict.get("client_name") or "Client",
            "num": inv_num,
            "tht": total_ht,
            "ttva": total_tva,
            "tttc": total_ttc,
            "ht_cents": ht_cents,
            "ttc_cents": ttc_cents,
            "vat_cents": vat_cents,
            "due_cents": ttc_cents,
            "issue": now,
            "due": due_date
        }).fetchone()
        
        db.execute(text("UPDATE quotes SET status = 'accepted' WHERE id::text = :id"), {"id": quote_id})
        db.commit()
        
        return {
            "status": "success",
            "message": "Facture finale générée avec succès",
            "invoice_id": str(inv_res[0]),
            "invoice_number": inv_num
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{quote_id}/sign")
def sign_quote(quote_id: str, db: Session = Depends(get_db)):
    sql = text("UPDATE quotes SET status = 'accepted' WHERE id::text = :id RETURNING id")
    res = db.execute(sql, {"id": quote_id}).fetchone()
    db.commit()
    if not res:
        raise HTTPException(status_code=404, detail="Devis non trouve")
    return {"status": "success", "quote_id": str(res[0])}

@router.get("/{quote_id}/pdf")
def get_quote_pdf(quote_id: str, db: Session = Depends(get_db)):
    quote = db.execute(text("SELECT * FROM quotes WHERE id::text = :id"), {"id": quote_id}).mappings().first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis non trouve")
    
    pdf_gen = PDFGenerator()
    items = [{
        "description": "Travaux de plomberie / sanitaires selon devis",
        "quantity": 1,
        "unit_price_ht": float(quote.get("total_ht") or 0),
        "total_ht": float(quote.get("total_ht") or 0)
    }]
    
    pdf_bytes = pdf_gen.generate_invoice_pdf(
        invoice_data=dict(quote),
        items=items,
        is_quote=True
    )
    num = quote.get("quote_number") or quote_id
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Devis_{num}.pdf"}
    )
"""

with open(quotes_path, "w", encoding="utf-8") as f:
    f.write(content.strip())
print(f"OK: Router Quotes mis a jour avec Acomptes : {quotes_path}")

# 2. Mise à jour de QuotesTable.tsx pour afficher les boutons Acompte 30% et Solde
current_dir = os.getcwd()
if os.path.basename(current_dir) == "backend":
    frontend_dir = os.path.join("..", "frontend")
else:
    frontend_dir = "frontend"

quotes_comp_path = os.path.join(frontend_dir, "src", "components", "QuotesTable.tsx")

quotes_full_content = """
import React, { useState, useEffect, useRef } from 'react';
import { FileSpreadsheet, Download, ArrowRight, Loader2, MessageCircle, PenTool, CheckCircle, X, RotateCcw, Coins } from 'lucide-react';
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
  const [depositLoadingId, setDepositLoadingId] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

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
    ctx.lineWidth = 2.5;
    ctx.lineCap = 'round';
    ctx.strokeStyle = '#1e293b';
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

  const handleGenerateDeposit = async (id: string, clientName?: string) => {
    setDepositLoadingId(id);
    setSuccessMsg(null);
    try {
      const res = await axios.post(`${API_BASE}/quotes/${id}/generate-deposit?percentage=30`);
      setSuccessMsg(`Facture d'acompte 30% (${res.data.amount_ttc} €) émise pour ${clientName || 'le client'} !`);
      setTimeout(() => setSuccessMsg(null), 5000);
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur generation acompte:", e);
    } finally {
      setDepositLoadingId(null);
    }
  };

  const handleConvertToInvoice = async (id: string, clientName?: string) => {
    setConvertingId(id);
    setSuccessMsg(null);
    try {
      await axios.post(`${API_BASE}/quotes/${id}/convert-to-invoice`);
      setSuccessMsg(`Facture finale émise pour ${clientName || 'le client'} !`);
      setTimeout(() => setSuccessMsg(null), 5000);
      fetchQuotes();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) { console.error(e); } finally { setConvertingId(null); }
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

  if (loading) return <div className="p-6 animate-pulse bg-white rounded-xl border">Chargement...</div>;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden mt-8">
      <div className="p-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-indigo-100 text-indigo-700 rounded-lg"><FileSpreadsheet size={22} /></div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">Devis & Propositions</h3>
            <p className="text-xs text-slate-500">Signature sur écran, émission d'Acompte (30%) et Facture de Solde</p>
          </div>
        </div>
        <span className="px-3 py-1 bg-indigo-50 text-indigo-700 font-bold text-xs rounded-full border border-indigo-200">
          {quotes.length} devis
        </span>
      </div>

      {successMsg && (
        <div className="m-4 p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg flex items-center gap-2 text-sm font-medium">
          <CheckCircle size={18} />
          <span>{successMsg}</span>
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b text-xs font-bold uppercase text-slate-400 bg-slate-50/30">
              <th className="py-3.5 px-6">N° Devis</th>
              <th className="py-3.5 px-6">Client</th>
              <th className="py-3.5 px-6 text-right">Montant TTC</th>
              <th className="py-3.5 px-6 text-center">Statut</th>
              <th className="py-3.5 px-6 text-right">Actions Chantier</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {quotes.map((q) => {
              const isAccepted = q.status?.toLowerCase() === 'accepted' || q.status?.toLowerCase() === 'accepté';
              const num = q.quote_number || "DEV";
              const amount = (q.total_ttc || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 });
              const waText = `Bonjour ${q.client_name || ''},\\n\\nMarc Plomberie SARL vous transmet votre devis n° ${num} d'un montant de ${amount} € TTC pour vos travaux.\\n\\nN'hésitez pas si vous avez des questions ou pour valider l'intervention.`;

              return (
                <tr key={q.id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-4 px-6 font-mono font-bold text-slate-900">{num}</td>
                  <td className="py-4 px-6 font-medium text-slate-800">{q.client_name}</td>
                  <td className="py-4 px-6 text-right font-bold text-slate-900">{amount} €</td>
                  <td className="py-4 px-6 text-center">
                    <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold ${
                      isAccepted ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-indigo-50 text-indigo-700 border border-indigo-200'
                    }`}>
                      {isAccepted ? <CheckCircle size={12}/> : null}
                      {isAccepted ? 'Signé' : 'En attente'}
                    </span>
                  </td>
                  <td className="py-4 px-6 text-right">
                    <div className="flex justify-end items-center gap-2">
                      {!isAccepted ? (
                        <button
                          onClick={() => setSigningQuote(q)}
                          className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-bold flex items-center gap-1.5 shadow-sm"
                        >
                          <PenTool size={13}/>
                          Faire Signer
                        </button>
                      ) : (
                        <>
                          <button
                            onClick={() => handleGenerateDeposit(q.id, q.client_name)}
                            disabled={depositLoadingId === q.id}
                            className="px-2.5 py-1.5 bg-amber-500 hover:bg-amber-600 text-white rounded-lg text-xs font-bold flex items-center gap-1 shadow-sm"
                            title="Générer la facture d'acompte de 30% pour commander le matériel"
                          >
                            {depositLoadingId === q.id ? <Loader2 size={13} className="animate-spin"/> : <Coins size={13}/>}
                            Acompte 30%
                          </button>

                          <button
                            onClick={() => handleConvertToInvoice(q.id, q.client_name)}
                            disabled={convertingId === q.id}
                            className="px-2.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-bold flex items-center gap-1 shadow-sm"
                            title="Chantier terminé : Générer la facture de solde finale"
                          >
                            {convertingId === q.id ? <Loader2 size={13} className="animate-spin"/> : <ArrowRight size={13}/>}
                            Solde
                          </button>
                        </>
                      )}

                      <a
                        href={getWhatsAppLink(q.client_phone, waText)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-2.5 py-1.5 bg-emerald-500 hover:bg-emerald-600 text-white rounded-lg text-xs font-bold flex items-center gap-1 shadow-sm"
                        title="Partager par WhatsApp"
                      >
                        <MessageCircle size={13} />
                      </a>

                      <button
                        onClick={() => handleDownloadPdf(q.id, num)}
                        disabled={downloadingId === q.id}
                        className="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold border border-slate-200"
                        title="Télécharger PDF"
                      >
                        {downloadingId === q.id ? <Loader2 size={13} className="animate-spin"/> : <Download size={13}/>}
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* MODAL SIGNATURE */}
      {signingQuote && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl">
            <h4 className="text-xl font-bold mb-1 text-slate-900">Signature du Devis #{signingQuote.quote_number}</h4>
            <p className="text-xs text-slate-500 mb-4">Client : {signingQuote.client_name} — Total : {(signingQuote.total_ttc || 0).toLocaleString('fr-FR')} € TTC</p>
            <div className="bg-amber-50 p-3 text-xs text-amber-800 mb-4 rounded-lg border border-amber-200">
              « Bon pour accord avant exécution des travaux. Lu et approuvé. » (Art. 1128 du Code civil)
            </div>
            <div className="border-2 border-dashed border-slate-300 rounded-xl bg-slate-50 relative">
              <canvas
                ref={canvasRef}
                width={460}
                height={180}
                className="w-full h-44 touch-none cursor-crosshair"
                onMouseDown={startDrawing}
                onMouseMove={draw}
                onMouseUp={() => setDrawing(false)}
                onTouchStart={startDrawing}
                onTouchMove={draw}
                onTouchEnd={() => setDrawing(false)}
              />
              {!hasDrawn && (
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none text-slate-400 text-sm">
                  Signez ici au doigt ou à la souris
                </div>
              )}
            </div>
            <div className="flex justify-between items-center mt-5 pt-3 border-t border-slate-100">
              <button
                onClick={() => { const c = canvasRef.current?.getContext('2d'); c?.clearRect(0,0,460,180); setHasDrawn(false); }}
                className="text-xs font-bold text-slate-500 hover:text-slate-800 flex items-center gap-1"
              >
                <RotateCcw size={13}/> Effacer
              </button>
              <div className="flex gap-2">
                <button onClick={() => setSigningQuote(null)} className="px-4 py-2 text-xs font-bold text-slate-400 hover:text-slate-600">
                  Annuler
                </button>
                <button
                  onClick={handleValidateSignature}
                  disabled={!hasDrawn || isSigning}
                  className="px-5 py-2.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-xl text-xs font-bold shadow-md flex items-center gap-1"
                >
                  {isSigning ? <Loader2 size={13} className="animate-spin"/> : <CheckCircle size={13}/>}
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
print(f"OK: QuotesTable avec Acompte 30% et Solde integre : {quotes_comp_path}")
