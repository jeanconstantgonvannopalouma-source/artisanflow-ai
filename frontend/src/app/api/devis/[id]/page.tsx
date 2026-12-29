'use client';

import React, { useEffect, useRef, useState } from 'react';
import { useParams } from 'next/navigation';

export default function SignatureDevisPage() {
  const params = useParams();
  const quoteId = params?.id as string;

  const [quote, setQuote] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [signerName, setSignerName] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);

  // Canvas pour la signature tactile
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [hasDrawn, setHasDrawn] = useState(false);

  useEffect(() => {
    if (!quoteId) return;
    fetch(`/api/devis/${quoteId}`)
      .then((res) => res.json())
      .then((data) => {
        if (data.quote) {
          setQuote(data.quote);
          if (data.quote.status === 'signed') {
            setSuccess(true);
          }
        }
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [quoteId]);

  // Fonctions de tracé Canvas (Tactile smartphone + Souris PC)
  const startDrawing = (e: any) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX || e.touches[0].clientX) - rect.left;
    const y = (e.clientY || e.touches[0].clientY) - rect.top;

    ctx.beginPath();
    ctx.moveTo(x, y);
    setIsDrawing(true);
  };

  const draw = (e: any) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX || e.touches[0].clientX) - rect.left;
    const y = (e.clientY || e.touches[0].clientY) - rect.top;

    ctx.lineWidth = 2.5;
    ctx.lineCap = 'round';
    ctx.strokeStyle = '#0f172a';
    ctx.lineTo(x, y);
    ctx.stroke();
    setHasDrawn(true);
  };

  const stopDrawing = () => {
    setIsDrawing(false);
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setHasDrawn(false);
  };

  // Soumission de la signature
  const handleSubmitSignature = async () => {
    if (!hasDrawn || !signerName.trim() || !acceptedTerms) {
      alert('Veuillez renseigner votre nom, cocher la case d’accord et apposer votre signature.');
      return;
    }

    const canvas = canvasRef.current;
    if (!canvas) return;
    const signatureImage = canvas.toDataURL('image/png');

    setIsSubmitting(true);
    try {
      const res = await fetch(`/api/devis/${quoteId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ signatureImage, signerName }),
      });

      const result = await res.json();
      if (res.ok) {
        setSuccess(true);
      } else {
        alert('Erreur : ' + result.error);
      }
    } catch (err: any) {
      alert('Erreur réseau lors de la validation : ' + err.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <p className="text-slate-600 font-medium">Chargement du devis...</p>
      </div>
    );
  }

  if (!quote) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 p-4">
        <div className="bg-white p-6 rounded-xl border shadow text-center max-w-md">
          <h2 className="text-xl font-bold text-red-600">Devis introuvable</h2>
          <p className="text-slate-600 mt-2 text-sm">Le lien que vous avez suivi est incorrect ou expiré.</p>
        </div>
      </div>
    );
  }

  const formattedAmount = quote.amount_ttc_cents
    ? (quote.amount_ttc_cents / 100).toLocaleString('fr-FR', { style: 'currency', currency: 'EUR' })
    : (quote.total_ttc || 0).toLocaleString('fr-FR', { style: 'currency', currency: 'EUR' });

  return (
    <div className="min-h-screen bg-slate-100 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-2xl mx-auto space-y-6">

        {/* En-tête artisan */}
        <div className="bg-slate-900 text-white p-6 rounded-2xl shadow-lg flex justify-between items-center">
          <div>
            <h1 className="text-xl font-bold tracking-tight">{quote.tenants?.company_name || 'ArtisanFlow BTP'}</h1>
            <p className="text-slate-400 text-xs mt-1">Devis officiel #{quote.quote_number}</p>
          </div>
          <div className="text-right">
            <span className="text-2xl font-black text-amber-400">{formattedAmount}</span>
            <span className="block text-[11px] text-slate-400 uppercase tracking-wider">TTC</span>
          </div>
        </div>

        {/* Écran de succès si déjà signé */}
        {success ? (
          <div className="bg-white p-8 rounded-2xl border border-emerald-200 shadow-sm text-center space-y-4">
            <div className="w-16 h-16 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center mx-auto text-3xl">
              ✓
            </div>
            <h2 className="text-2xl font-bold text-slate-900">Devis validé et signé !</h2>
            <p className="text-slate-600 text-sm max-w-md mx-auto">
              Merci, votre validation a bien été enregistrée pour <strong>{quote.tenants?.company_name}</strong>. Une copie a été archivée.
            </p>
          </div>
        ) : (
          /* Formulaire de signature tactile */
          <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-sm space-y-6">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Validation & Signature électronique</h2>
              <p className="text-sm text-slate-500 mt-1">
                Veuillez vérifier les informations ci-dessous et signer dans le cadre prévu.
              </p>
            </div>

            {/* Nom du signataire */}
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
                Nom et Prénom du signataire *
              </label>
              <input
                type="text"
                value={signerName}
                onChange={(e) => setSignerName(e.target.value)}
                placeholder="Ex: Jean Dupont"
                className="w-full px-4 py-3 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-amber-500 text-slate-900 text-sm"
              />
            </div>

            {/* Zone de signature Pad */}
            <div>
              <div className="flex justify-between items-center mb-2">
                <label className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
                  Signature au doigt ou à la souris *
                </label>
                <button
                  type="button"
                  onClick={clearCanvas}
                  className="text-xs text-slate-500 hover:text-red-600 font-medium underline"
                >
                  Effacer
                </button>
              </div>

              <div className="border-2 border-dashed border-slate-300 rounded-xl bg-slate-50 overflow-hidden touch-none">
                <canvas
                  ref={canvasRef}
                  width={600}
                  height={180}
                  className="w-full h-[180px] cursor-crosshair"
                  onMouseDown={startDrawing}
                  onMouseMove={draw}
                  onMouseUp={stopDrawing}
                  onMouseLeave={stopDrawing}
                  onTouchStart={startDrawing}
                  onTouchMove={draw}
                  onTouchEnd={stopDrawing}
                />
              </div>
              <p className="text-[11px] text-slate-400 mt-1">Signez directement à l'intérieur du cadre ci-dessus.</p>
            </div>

            {/* Case mention légale BTP */}
            <div className="flex items-start gap-3 pt-2">
              <input
                id="terms"
                type="checkbox"
                checked={acceptedTerms}
                onChange={(e) => setAcceptedTerms(e.target.checked)}
                className="mt-1 h-4 w-4 rounded border-slate-300 text-amber-600 focus:ring-amber-500 cursor-pointer"
              />
              <label htmlFor="terms" className="text-xs text-slate-600 cursor-pointer select-none">
                Je confirme avoir pris connaissance du devis et valide par la présente la commande avec la mention 
                <strong> « Bon pour accord et exécution des travaux »</strong>.
              </label>
            </div>

            {/* Bouton de confirmation */}
            <button
              type="button"
              onClick={handleSubmitSignature}
              disabled={isSubmitting || !hasDrawn || !signerName.trim() || !acceptedTerms}
              className={`w-full py-3.5 px-6 rounded-xl font-bold text-white shadow-md transition-all duration-200 ${
                isSubmitting || !hasDrawn || !signerName.trim() || !acceptedTerms
                  ? 'bg-slate-300 cursor-not-allowed shadow-none'
                  : 'bg-amber-500 hover:bg-amber-600 active:scale-[0.99]'
              }`}
            >
              {isSubmitting ? 'Enregistrement de la signature...' : '✓ Valider et Signer le Devis'}
            </button>
          </div>
        )}

      </div>
    </div>
  );
}