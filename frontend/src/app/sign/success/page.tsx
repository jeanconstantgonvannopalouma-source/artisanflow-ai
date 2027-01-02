"use client";

import React, { Suspense } from "react";
import Link from "next/link";
import { CheckCircle2, ShieldCheck, ArrowRight, Building2, Download } from "lucide-react";

function SignSuccessContent() {
  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-3xl p-8 border border-slate-200 text-center shadow-xl space-y-6">
        <div className="inline-flex p-4 bg-emerald-50 text-emerald-600 rounded-3xl border border-emerald-100">
          <CheckCircle2 size={48} />
        </div>

        <div>
          <h1 className="text-2xl font-black text-slate-900">Devis Validé & Signé</h1>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            Votre signature a été enregistrée avec succès. Votre artisan a été notifié en temps réel et prépare votre chantier.
          </p>
        </div>

        <div className="p-4 bg-slate-50 rounded-2xl border border-slate-100 text-left space-y-2">
          <div className="flex items-center gap-2 text-xs font-bold text-slate-700">
            <ShieldCheck size={16} className="text-emerald-600" />
            <span>Preuve d'engagement juridique eIDAS</span>
          </div>
          <p className="text-[11px] text-slate-500 leading-relaxed">
            Les relances automatiques ont été désactivées pour ce dossier. Une copie de confirmation a été transmise.
          </p>
        </div>

        <div className="pt-2">
          <Link
            href="/"
            className="inline-flex items-center justify-center gap-2 w-full py-3.5 bg-slate-900 hover:bg-slate-800 text-white rounded-xl text-xs font-bold transition shadow-lg shadow-slate-900/10"
          >
            <span>Retour à l'accueil</span>
            <ArrowRight size={16} />
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function SignSuccessPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-50 flex items-center justify-center text-xs text-slate-400">Chargement...</div>}>
      <SignSuccessContent />
    </Suspense>
  );
}
