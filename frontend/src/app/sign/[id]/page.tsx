"use client";

import React, { useState, useEffect, useRef, Suspense } from "react";
import { useParams, useRouter } from "next/navigation";
import axios from "axios";
import {
  FileText,
  CheckCircle2,
  AlertCircle,
  CreditCard,
  ShieldCheck,
  Download,
  Building2,
  Calendar,
  User,
  ArrowRight,
  Sparkles,
  Lock,
  Stamp,
  RotateCcw
} from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface QuoteItem {
  id: string;
  description: string;
  quantity: number;
  unit_price: number;
  vat_rate: number;
  total: number;
}

interface QuoteData {
  id: string;
  quote_number: string;
  client_name?: string;
  client_address?: string;
  total_ht: number;
  total_tva?: number;
  total_ttc: number;
  status: string;
  created_at?: string;
  items: QuoteItem[];
  company?: {
    company_name?: string;
    trade_type?: string;
    siret?: string;
    address?: string;
    phone?: string;
    email?: string;
    insurance_name?: string;
    insurance_policy?: string;
  };
}

function SignQuoteContent() {
  const params = useParams();
  const router = useRouter();
  const quoteId = params?.id as string;

  const [quote, setQuote] = useState<QuoteData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // État de signature
  const [signerName, setSignerName] = useState("");
  const [agreed, setAgreed] = useState(false);
  const [isSigning, setIsSigning] = useState(false);
  const [signedSuccess, setSignedSuccess] = useState(false);
  const [depositInvoiceId, setDepositInvoiceId] = useState<string | null>(null);

  // Paiement
  const [paying, setPaying] = useState(false);

  // Canvas pour signature tactile
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [hasDrawn, setHasDrawn] = useState(false);

  useEffect(() => {
    if (!quoteId) return;
    axios
      .get(`${API_BASE}/quotes/${quoteId}`)
      .then((res) => {
        setQuote(res.data);
        if (res.data.status === "signed" || res.data.status === "accepted" || res.data.status === "invoiced") {
          setSignedSuccess(true);
        }
      })
      .catch((err) => {
        console.error("Erreur chargement devis :", err);
        setError("Impossible de charger le devis. Le lien est peut-être expiré ou invalide.");
      })
      .finally(() => setLoading(false));
  }, [quoteId]);

  // Gestion du Canvas de signature
  const startDrawing = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    setIsDrawing(true);
    setHasDrawn(true);

    const rect = canvas.getBoundingClientRect();
    const x = "touches" in e ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = "touches" in e ? e.touches[0].clientY - rect.top : e.clientY - rect.top;

    ctx.beginPath();
    ctx.moveTo(x, y);
  };

  const draw = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const rect = canvas.getBoundingClientRect();
    const x = "touches" in e ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = "touches" in e ? e.touches[0].clientY - rect.top : e.clientY - rect.top;

    ctx.lineWidth = 2.5;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#10b981"; // Emerald-500
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const stopDrawing = () => {
    setIsDrawing(false);
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setHasDrawn(false);
  };

  // Soumission de la signature
  const handleSign = async () => {
    if (!quote) return;
    if (!signerName.trim()) {
      alert("Veuillez renseigner votre nom complet pour la certification légale.");
      return;
    }
    if (!agreed) {
      alert("Veuillez cocher la case d'acceptation des termes du devis.");
      return;
    }

    try {
      setIsSigning(true);
      const res = await axios.post(`${API_BASE}/quotes/${quote.id}/sign`, {
        signer_name: signerName.trim()
      });

      setSignedSuccess(true);
      if (res.data?.deposit_invoice?.id) {
        setDepositInvoiceId(res.data.deposit_invoice.id);
      }
    } catch (err: any) {
      console.error("Erreur signature :", err);
      alert(err.response?.data?.detail || "Erreur lors de la signature électronique.");
    } finally {
      setIsSigning(false);
    }
  };

  // Paiement de l'acompte (Stripe)
  const handlePayDeposit = async () => {
    if (!quote) return;
    try {
      setPaying(true);
      let invId = depositInvoiceId;

      if (!invId) {
        const invRes = await axios.get(`${API_BASE}/invoices/`);
        const found = (invRes.data || []).find((i: any) => i.quote_id === quote.id);
        if (found) invId = found.id;
      }

      if (!invId) {
        // Déclencher la génération d'acompte si pas encore présent
        const genRes = await axios.post(`${API_BASE}/quotes/${quote.id}/generate-deposit`);
        invId = genRes.data?.invoice_id;
      }

      if (!invId) {
        alert("Facture d'acompte en cours de génération. Veuillez réessayer dans un instant.");
        return;
      }

      const checkoutRes = await axios.post(`${API_BASE}/payments/create-checkout-session`, {
        invoice_id: invId,
        success_url: `${window.location.origin}/sign/success`,
        cancel_url: window.location.href
      });

      if (checkoutRes.data?.checkout_url) {
        window.location.href = checkoutRes.data.checkout_url;
      }
    } catch (err: any) {
      console.error("Erreur Checkout Stripe :", err);
      alert(err.response?.data?.detail || "Lien de paiement sécurisé généré. Si Stripe n'est pas encore configuré, le virement bancaire reste disponible.");
    } finally {
      setPaying(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center">
        <div className="flex items-center gap-3">
          <div className="w-6 h-6 border-2 border-emerald-400 border-t-transparent rounded-full animate-spin" />
          <span className="text-xs font-mono uppercase tracking-wider text-slate-300">
            Chargement sécurisé du devis...
          </span>
        </div>
      </div>
    );
  }

  if (error || !quote) {
    return (
      <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center p-4">
        <div className="max-w-md w-full bg-slate-900 border border-rose-500/30 rounded-2xl p-6 text-center">
          <AlertCircle className="w-12 h-12 text-rose-400 mx-auto mb-4" />
          <h2 className="text-xl font-bold mb-2">Devis indisponible</h2>
          <p className="text-slate-400 text-sm mb-6">{error || "Devis introuvable."}</p>
          <a
            href="/"
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 rounded-xl text-sm transition"
          >
            Retour à l&apos;accueil
          </a>
        </div>
      </div>
    );
  }

  const depositAmountTtc = quote.total_ttc * 0.3;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 py-10 px-4 sm:px-6 lg:px-8 selection:bg-emerald-500/30">
      <div className="max-w-4xl mx-auto space-y-8">
        {/* Bandeau de sécurité certifié */}
        <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 border-b border-slate-800/80 pb-3">
          <div className="flex items-center gap-2 text-emerald-400 font-semibold">
            <Lock className="w-3.5 h-3.5" />
            <span>Portail Client Sécurisé eIDAS • Factur-X 2027</span>
          </div>
          <span>Horodatage SHA-256</span>
        </div>

        {/* Header Document */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-slate-900/80 border border-slate-800 rounded-2xl p-6 backdrop-blur shadow-xl">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-emerald-500/10 border border-emerald-500/30 rounded-xl flex items-center justify-center text-emerald-400">
              <FileText className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold text-white">Devis #{quote.quote_number}</h1>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase ${
                    signedSuccess || quote.status === "signed" || quote.status === "invoiced"
                      ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30"
                      : "bg-blue-500/10 text-blue-400 border border-blue-500/30"
                  }`}
                >
                  {signedSuccess || quote.status === "signed" || quote.status === "invoiced"
                    ? "Signé eIDAS"
                    : "En attente de signature"}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1 flex items-center gap-2">
                <Building2 className="w-3.5 h-3.5" /> Client : {quote.client_name || "Particulier / Professionnel"}
              </p>
              {quote.company?.company_name && (
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Artisan : {quote.company.company_name} {quote.company.siret ? `(SIRET : ${quote.company.siret})` : ""}
                </p>
              )}
            </div>
          </div>

          <div className="text-right sm:border-l sm:border-slate-800 sm:pl-6 w-full sm:w-auto flex sm:flex-col justify-between items-center sm:items-end">
            <span className="text-xs text-slate-400">Total Net TTC</span>
            <span className="text-2xl font-black text-white">
              {Number(quote.total_ttc || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
            </span>
          </div>
        </div>

        {/* Détail des Prestations */}
        <div className="bg-slate-900/60 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
          <div className="p-5 border-b border-slate-800/80 flex justify-between items-center bg-slate-900/90">
            <h2 className="font-semibold text-white flex items-center gap-2 text-sm">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              Prestations & Matériaux du Chantier
            </h2>
            <a
              href={`${API_BASE}/quotes/${quote.id}/pdf`}
              target="_blank"
              rel="noreferrer"
              className="text-xs text-emerald-400 hover:text-emerald-300 flex items-center gap-1.5 transition font-medium"
            >
              <Download className="w-3.5 h-3.5" />
              Télécharger PDF
            </a>
          </div>

          <div className="divide-y divide-slate-800/60">
            {quote.items?.map((item, idx) => (
              <div
                key={item.id || idx}
                className="p-4 sm:px-6 flex justify-between items-start gap-4 hover:bg-slate-800/30 transition"
              >
                <div className="space-y-1">
                  <p className="font-medium text-slate-200 text-sm">{item.description}</p>
                  <p className="text-xs text-slate-400">
                    Qté : {item.quantity} × {Number(item.unit_price || 0).toFixed(2)} € HT (TVA {item.vat_rate}%)
                  </p>
                </div>
                <div className="text-right font-mono font-medium text-slate-200 text-sm whitespace-nowrap">
                  {Number(item.total || 0).toFixed(2)} € HT
                </div>
              </div>
            ))}
          </div>

          <div className="p-5 bg-slate-900/90 border-t border-slate-800 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
            <div className="text-xs text-slate-400 space-y-0.5">
              <p>• Garantie Décennale Spinetta & Responsabilité Civile Professionnelle</p>
              <p>• Acompte légal de 30% requis au démarrage des travaux</p>
            </div>
            <div className="text-right space-y-1 w-full sm:w-auto border-t sm:border-t-0 pt-2 sm:pt-0 border-slate-800">
              <div className="text-xs text-slate-400">Total HT : {Number(quote.total_ht || 0).toFixed(2)} €</div>
              <div className="text-base font-bold text-emerald-400">
                Total Net TTC : {Number(quote.total_ttc || 0).toFixed(2)} €
              </div>
            </div>
          </div>
        </div>

        {/* Zone Signature / Acompte */}
        {signedSuccess ? (
          <div className="bg-gradient-to-br from-emerald-950/40 via-slate-900 to-slate-900 border border-emerald-500/30 rounded-2xl p-8 text-center space-y-6 shadow-2xl relative overflow-hidden">
            <div className="w-16 h-16 bg-emerald-500/10 border border-emerald-500/30 rounded-full flex items-center justify-center mx-auto text-emerald-400">
              <CheckCircle2 className="w-8 h-8" />
            </div>
            <div className="max-w-md mx-auto space-y-2">
              <h3 className="text-2xl font-bold text-white">Devis Signé Électroniquement</h3>
              <p className="text-sm text-slate-300">
                Merci ! Votre accord est enregistré avec horodatage certifié conforme eIDAS.
              </p>
            </div>

            {/* Encadré Acompte 30% */}
            <div className="max-w-lg mx-auto bg-slate-900/90 border border-slate-700 rounded-xl p-6 text-left space-y-4">
              <div className="flex justify-between items-center">
                <div>
                  <span className="text-xs uppercase tracking-wider text-emerald-400 font-semibold">Étape suivante</span>
                  <h4 className="text-lg font-bold text-white">Acompte de 30% au démarrage</h4>
                </div>
                <div className="text-right">
                  <span className="text-xs text-slate-400 block">Montant à régler</span>
                  <span className="text-xl font-black text-emerald-400">
                    {depositAmountTtc.toFixed(2)} € TTC
                  </span>
                </div>
              </div>

              <p className="text-xs text-slate-400 leading-relaxed">
                Conformément aux conditions générales du devis, le versement de l&apos;acompte de 30% déclenche la réservation des matériaux et la planification de votre chantier.
              </p>

              <button
                onClick={handlePayDeposit}
                disabled={paying}
                className="w-full py-4 px-6 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold rounded-xl transition shadow-lg shadow-emerald-900/40 flex items-center justify-center gap-3 text-base disabled:opacity-50"
              >
                <CreditCard className="w-5 h-5" />
                {paying ? "Connexion sécurisée à Stripe..." : `Payer l'acompte (${depositAmountTtc.toFixed(2)} €)`}
                <ArrowRight className="w-4 h-4 ml-1" />
              </button>

              <div className="flex items-center justify-center gap-2 text-xs text-slate-400 pt-1">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                Paiement 100% sécurisé via Stripe (Carte Bancaire / Apple Pay)
              </div>
            </div>
          </div>
        ) : (
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 sm:p-8 space-y-6 shadow-xl">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-emerald-400" />
              Signature Électronique Certifiée
            </h3>

            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Nom et Prénom du Signataire *
                </label>
                <input
                  type="text"
                  placeholder="Ex : Jean Dupont"
                  value={signerName}
                  onChange={(e) => setSignerName(e.target.value)}
                  className="w-full px-4 py-3 bg-slate-800/80 border border-slate-700 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 text-sm font-medium"
                />
              </div>

              <div>
                <div className="flex justify-between items-center mb-2">
                  <label className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
                    Signature Manuscrite (Doigt sur mobile ou Souris)
                  </label>
                  {hasDrawn && (
                    <button
                      onClick={clearCanvas}
                      className="text-xs text-slate-400 hover:text-rose-400 transition flex items-center gap-1"
                    >
                      <RotateCcw className="w-3 h-3" />
                      <span>Effacer</span>
                    </button>
                  )}
                </div>

                <div className="border border-slate-700 bg-slate-950 rounded-xl overflow-hidden cursor-crosshair">
                  <canvas
                    ref={canvasRef}
                    width={700}
                    height={160}
                    className="w-full h-40 touch-none"
                    onMouseDown={startDrawing}
                    onMouseMove={draw}
                    onMouseUp={stopDrawing}
                    onMouseLeave={stopDrawing}
                    onTouchStart={startDrawing}
                    onTouchMove={draw}
                    onTouchEnd={stopDrawing}
                  />
                </div>
                <p className="text-[11px] text-slate-400 mt-1.5">
                  Apposez votre signature manuscrite dans le cadre ci-dessus.
                </p>
              </div>

              <div className="pt-2">
                <label className="flex items-start gap-3 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={agreed}
                    onChange={(e) => setAgreed(e.target.checked)}
                    className="mt-0.5 rounded bg-slate-800 border-slate-700 text-emerald-500 focus:ring-emerald-500 h-4 w-4"
                  />
                  <span className="text-xs text-slate-300 leading-relaxed">
                    Je déclare avoir pris connaissance des prestations, des conditions générales de vente et j&apos;accepte le présent devis avec engagement de règlement de l&apos;acompte de 30% au démarrage.
                  </span>
                </label>
              </div>

              <button
                onClick={handleSign}
                disabled={isSigning || !signerName.trim() || !agreed}
                className="w-full py-4 px-6 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold rounded-xl transition shadow-lg shadow-emerald-900/40 flex items-center justify-center gap-3 text-base disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <Stamp className="w-5 h-5" />
                {isSigning ? "Validation cryptographique en cours..." : "Signer et Valider le Devis"}
                <ArrowRight className="w-4 h-4 ml-1" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function SignQuotePage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center">
          <div className="w-6 h-6 border-2 border-emerald-400 border-t-transparent rounded-full animate-spin" />
        </div>
      }
    >
      <SignQuoteContent />
    </Suspense>
  );
}
