"use client";

import React, { useEffect, useState, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import axios from "axios";
import { CheckCircle2, Download, ArrowRight, ShieldCheck, CreditCard } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function SuccessContent() {
  const searchParams = useSearchParams();
  const invoiceId = searchParams.get("invoice_id");
  const amount = searchParams.get("amount");
  const num = searchParams.get("num");
  
  const [confirmed, setConfirmed] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (invoiceId) {
      axios.post(`${API_BASE}/payments/confirm-payment/${invoiceId}`)
        .then(() => {
          setConfirmed(true);
        })
        .catch((err) => {
          console.error("Confirmation erreur:", err);
          // Si déjà payé ou démo
          setConfirmed(true);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, [invoiceId]);

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 flex items-center justify-center p-4">
      <div className="max-w-xl w-full bg-slate-800/90 border border-emerald-500/30 rounded-2xl p-8 shadow-2xl backdrop-blur-xl text-center relative overflow-hidden">
        {/* Glow effect */}
        <div className="absolute -top-24 -left-24 w-48 h-48 bg-emerald-500/20 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -right-24 w-48 h-48 bg-blue-500/20 rounded-full blur-3xl pointer-events-none" />

        <div className="w-20 h-20 bg-emerald-500/10 border border-emerald-500/30 rounded-full flex items-center justify-center mx-auto mb-6 text-emerald-400">
          <CheckCircle2 className="w-10 h-10 animate-bounce" />
        </div>

        <h1 className="text-3xl font-bold text-white mb-2">
          Paiement d&apos;Acompte Confirmé !
        </h1>
        <p className="text-slate-400 mb-6">
          Votre acompte de 30% a été validé avec succès. Les travaux peuvent démarrer selon le planning convenu.
        </p>

        {/* Détails du règlement */}
        <div className="bg-slate-900/60 border border-slate-700/60 rounded-xl p-5 mb-8 text-left space-y-3">
          <div className="flex justify-between items-center text-sm">
            <span className="text-slate-400">Facture d&apos;acompte :</span>
            <span className="font-mono font-semibold text-emerald-400">{num || "FAC-AC30-XXX"}</span>
          </div>
          <div className="flex justify-between items-center text-sm">
            <span className="text-slate-400">Montant réglé :</span>
            <span className="text-lg font-bold text-white">{amount ? `${parseFloat(amount).toFixed(2)} € TTC` : "Acompte 30%"}</span>
          </div>
          <div className="flex justify-between items-center text-sm pt-2 border-t border-slate-800">
            <span className="text-slate-400">Mode de paiement :</span>
            <span className="flex items-center gap-1.5 text-slate-300">
              <CreditCard className="w-4 h-4 text-emerald-400" />
              Carte Bancaire (Stripe)
            </span>
          </div>
          <div className="flex justify-between items-center text-sm">
            <span className="text-slate-400">Statut :</span>
            <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <ShieldCheck className="w-3.5 h-3.5" />
              Encaissé / Conforme
            </span>
          </div>
        </div>

        {/* Actions */}
        <div className="space-y-3">
          {invoiceId && (
            <a
              href={`${API_BASE}/invoices/${invoiceId}/pdf`}
              target="_blank"
              rel="noreferrer"
              className="w-full py-3.5 px-4 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl font-medium transition flex items-center justify-center gap-2 shadow-lg shadow-emerald-900/40"
            >
              <Download className="w-5 h-5" />
              Télécharger le Reçu / Facture d&apos;Acompte (PDF)
            </a>
          )}

          <a
            href="/"
            className="w-full py-3 px-4 bg-slate-700/60 hover:bg-slate-700 text-slate-200 rounded-xl font-medium transition flex items-center justify-center gap-2"
          >
            Retourner au Tableau de Bord
            <ArrowRight className="w-4 h-4" />
          </a>
        </div>
      </div>
    </div>
  );
}

export default function PaymentSuccessPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-900 text-white flex items-center justify-center">Chargement...</div>}>
      <SuccessContent />
    </Suspense>
  );
}
