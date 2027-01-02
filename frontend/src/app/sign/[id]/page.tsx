"use client";

import React, { useState, useEffect, useRef, Suspense } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  FileText, CheckCircle2, AlertCircle, ShieldCheck, Download,
  Building2, Calendar, User, ArrowRight, Sparkles, Lock, RotateCcw, Loader2
} from "lucide-react";

function SignQuoteContent() {
  const params = useParams();
  const router = useRouter();
  const quoteId = params?.id as string;

  const [loading, setLoading] = useState(true);
  const [signing, setSigning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [quote, setQuote] = useState<any>(null);

  // Formulaire de signature
  const [signerName, setSignerName] = useState("");
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [signedSuccess, setSignedSuccess] = useState(false);

  // Canvas tactile de signature
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [hasDrawn, setHasDrawn] = useState(false);

  // Charger les données du devis
  useEffect(() => {
    async function fetchQuote() {
      if (!quoteId) return;
      try {
        setLoading(true);
        const res = await fetch(`/api/devis/${quoteId}`);
        const data = await res.json();

        if (!res.ok || data.error) {
          throw new Error(data.error || "Devis introuvable.");
        }

        setQuote(data.quote);
        if (data.quote.status === "signed") {
          setSignedSuccess(true);
        }
      } catch (err: any) {
        setError(err.message || "Erreur lors du chargement du devis.");
      } finally {
        setLoading(false);
      }
    }

    fetchQuote();
  }, [quoteId]);

  // Initialisation du Canvas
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
    ctx.strokeStyle = "#0f172a";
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
  const handleSubmitSignature = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!signerName || !hasDrawn || !acceptedTerms) {
      setError("Veuillez remplir votre nom, signer dans le cadre et accepter les conditions.");
      return;
    }

    const canvas = canvasRef.current;
    const signatureImage = canvas ? canvas.toDataURL("image/png") : "";

    setSigning(true);
    setError(null);

    try {
      const res = await fetch(`/api/devis/${quoteId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          signerName,
          signatureImage,
        }),
      });

      const data = await res.json();
      if (!res.ok || data.error) {
        throw new Error(data.error || "Erreur lors de la signature.");
      }

      setSignedSuccess(true);
    } catch (err: any) {
      setError(err.message || "Erreur lors de la validation du devis.");
    } finally {
      setSigning(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
        <div className="text-center space-y-3">
          <Loader2 className="w-10 h-10 animate-spin text-blue-600 mx-auto" />
          <p className="text-xs font-bold text-slate-600 uppercase tracking-wider">Chargement sécurisé du devis...</p>
        </div>
      </div>
    );
  }

  if (error && !quote) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
        <div className="max-w-md w-full bg-white rounded-3xl p-8 border border-slate-200 text-center shadow-xl">
          <div className="p-3 bg-rose-50 text-rose-600 rounded-2xl inline-flex mb-4">
            <AlertCircle size={32} />
          </div>
          <h2 className="text-lg font-black text-slate-900">Devis Introuvable</h2>
          <p className="text-xs text-slate-500 mt-2 mb-6">{error}</p>
        </div>
      </div>
    );
  }

  const tenant = quote?.tenants;
  const client = quote?.clients;
  const amountStr = quote?.total_ttc
    ? `${Number(quote.total_ttc).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €`
    : quote?.amount_ttc_cents
    ? `${(quote.amount_ttc_cents / 100).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €`
    : "0.00 €";

  return (
    <div className="min-h-screen bg-slate-50 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-3xl mx-auto space-y-6">
        {/* En-tête Devis */}
        <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 bg-blue-50 text-blue-700 rounded-full text-xs font-bold mb-2">
              <Building2 size={14} />
              <span>{tenant?.company_name || "Artisan BTP"}</span>
            </div>
            <h1 className="text-2xl font-black text-slate-900">Devis N° {quote?.quote_number}</h1>
            <p className="text-xs text-slate-500 mt-1">
              Émis le {new Date(quote?.created_at).toLocaleDateString("fr-FR")} • Valable 3 mois
            </p>
          </div>

          <div className="text-right sm:text-right bg-slate-50 px-4 py-3 rounded-2xl border border-slate-100">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Montant Total TTC</span>
            <span className="text-xl font-black text-blue-600">{amountStr}</span>
          </div>
        </div>

        {signedSuccess ? (
          <div className="bg-emerald-50 border border-emerald-200 rounded-3xl p-8 text-center space-y-4 shadow-sm">
            <div className="inline-flex p-4 bg-emerald-100 text-emerald-700 rounded-3xl">
              <CheckCircle2 size={40} />
            </div>
            <h2 className="text-2xl font-black text-emerald-900">Devis Validé & Signé avec succès !</h2>
            <p className="text-xs text-emerald-700 max-w-md mx-auto leading-relaxed">
              Votre artisan a été immédiatement notifié de votre accord. Vous allez recevoir une confirmation par email et les relances automatiques ont été désactivées.
            </p>
            <div className="pt-4">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-800 bg-emerald-100/70 px-4 py-2 rounded-xl">
                <ShieldCheck size={16} />
                <span>Signature électronique certifiée eIDAS & Code Civil</span>
              </span>
            </div>
          </div>
        ) : (
          <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200">
            <div className="border-b border-slate-100 pb-4 mb-6">
              <h2 className="text-lg font-black text-slate-900 flex items-center gap-2">
                <Lock size={18} className="text-blue-600" />
                <span>Signature Électronique Sécurisée</span>
              </h2>
              <p className="text-xs text-slate-500 mt-1">
                Veuillez apposer votre signature tactile ci-dessous pour valider ce devis et engager les travaux.
              </p>
            </div>

            {error && (
              <div className="mb-6 p-4 bg-rose-50 border border-rose-200 rounded-2xl flex items-center gap-2 text-rose-700 text-xs font-semibold">
                <AlertCircle size={16} className="shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmitSignature} className="space-y-6">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                  Nom et Prénom du Signataire
                </label>
                <div className="relative">
                  <User size={18} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                  <input
                    type="text"
                    required
                    placeholder="Ex: M. Jean Dupont"
                    defaultValue={client?.name || ""}
                    onChange={(e) => setSignerName(e.target.value)}
                    className="w-full pl-10 pr-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-xs font-semibold focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center mb-2">
                  <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider">
                    Signature Manuscrite (Doigt ou Souris)
                  </label>
                  <button
                    type="button"
                    onClick={clearCanvas}
                    className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-400 hover:text-slate-700"
                  >
                    <RotateCcw size={12} />
                    <span>Effacer</span>
                  </button>
                </div>

                <div className="border-2 border-dashed border-slate-300 rounded-2xl bg-slate-50/70 p-2 touch-none relative">
                  <canvas
                    ref={canvasRef}
                    width={600}
                    height={200}
                    className="w-full h-40 bg-white rounded-xl border border-slate-200 cursor-crosshair"
                    onMouseDown={startDrawing}
                    onMouseMove={draw}
                    onMouseUp={stopDrawing}
                    onMouseLeave={stopDrawing}
                    onTouchStart={startDrawing}
                    onTouchMove={draw}
                    onTouchEnd={stopDrawing}
                  />
                  {!hasDrawn && (
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none text-slate-400 text-xs font-medium">
                      Signez ici avec votre doigt ou votre souris
                    </div>
                  )}
                </div>
              </div>

              <div className="flex items-start gap-3 p-3 bg-slate-50 rounded-xl border border-slate-200">
                <input
                  type="checkbox"
                  id="terms"
                  required
                  checked={acceptedTerms}
                  onChange={(e) => setAcceptedTerms(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                />
                <label htmlFor="terms" className="text-xs text-slate-600 leading-relaxed cursor-pointer">
                  Je reconnais avoir pris connaissance du devis <strong>{quote?.quote_number}</strong> et j'accepte expressément la réalisation des travaux selon les termes convenus (mention <em>« Bon pour accord »</em>).
                </label>
              </div>

              <button
                type="submit"
                disabled={signing || !hasDrawn}
                className="w-full py-4 bg-emerald-600 hover:bg-emerald-700 text-white rounded-2xl text-xs font-bold uppercase tracking-wider shadow-lg shadow-emerald-500/20 transition disabled:opacity-50 flex items-center justify-center gap-2"
              >
                <span>{signing ? "Validation en cours..." : "Valider et Signer le Devis"}</span>
                <ArrowRight size={16} />
              </button>
            </form>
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
        <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
          <div className="text-center space-y-3">
            <Loader2 className="w-10 h-10 animate-spin text-blue-600 mx-auto" />
            <p className="text-xs font-bold text-slate-600 uppercase tracking-wider">Chargement sécurisé...</p>
          </div>
        </div>
      }
    >
      <SignQuoteContent />
    </Suspense>
  );
}
