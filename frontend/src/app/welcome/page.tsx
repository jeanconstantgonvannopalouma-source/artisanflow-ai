"use client";
import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { Wrench, Sparkles, ShieldCheck, ArrowRight, Zap, FileText, Calendar, Users, CheckCircle2 } from 'lucide-react';

export default function LandingPage() {
  const [currentYear, setCurrentYear] = useState(2026);

  useEffect(() => {
    setCurrentYear(new Date().getFullYear());
  }, []);

  return (
    <div className="min-h-screen bg-slate-900 text-white font-sans selection:bg-blue-600 selection:text-white">
      {/* Header */}
      <header className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between border-b border-slate-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-lg shadow-blue-500/30">
            <Wrench className="w-5 h-5" />
          </div>
          <span className="font-black text-xl tracking-tight text-white">
            ArtisanFlow <span className="text-blue-500">AI</span>
          </span>
        </div>

        <div className="flex items-center gap-4">
          <Link
            href="/login"
            className="text-sm font-semibold text-slate-300 hover:text-white transition px-4 py-2"
          >
            Connexion
          </Link>
          <Link
            href="/register"
            className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-sm font-bold rounded-xl shadow-lg shadow-blue-600/30 transition flex items-center gap-2"
          >
            Essai Gratuit
            <ArrowRight size={16} />
          </Link>
        </div>
      </header>

      {/* Hero Section */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-16 text-center">
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400 text-xs font-bold uppercase tracking-wider mb-6">
          <Sparkles size={14} />
          L'OS Administratif & Financier dopé à l'IA pour Artisans du Bâtiment
        </div>

        <h1 className="text-4xl sm:text-6xl font-black text-white tracking-tight leading-tight max-w-4xl mx-auto mb-6">
          Transforme tes notes de chantier en <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-indigo-400">Devis & Factures Pro</span> en 2 secondes.
        </h1>

        <p className="text-base sm:text-lg text-slate-400 max-w-2xl mx-auto mb-10">
          Dictée vocale sur le chantier, OCR intelligent de factures fournisseurs, planning de tournée GPS et relances automatiques. Fini la corvée administrative le soir dans le camion.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
          <Link
            href="/register"
            className="w-full sm:w-auto px-8 py-4 bg-blue-600 hover:bg-blue-500 text-white font-bold text-base rounded-2xl shadow-xl shadow-blue-600/30 transition flex items-center justify-center gap-3 group"
          >
            Démarrer mon essai gratuit
            <ArrowRight size={18} className="group-hover:translate-x-1 transition" />
          </Link>

          <Link
            href="/login"
            className="w-full sm:w-auto px-8 py-4 bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold text-base rounded-2xl border border-slate-700 transition"
          >
            Accéder à mon espace
          </Link>
        </div>
      </section>

      {/* Features Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 border-t border-slate-800">
        <div className="text-center max-w-3xl mx-auto mb-16">
          <h2 className="text-2xl sm:text-4xl font-black text-white mb-4">
            Tout ce dont un artisan a besoin pour piloter son entreprise
          </h2>
          <p className="text-slate-400 text-sm sm:text-base">
            Conçu spécifiquement pour les plombiers, électriciens, maçons et entreprises générales du bâtiment.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="bg-slate-800/50 border border-slate-700/80 rounded-3xl p-8 hover:border-blue-500/50 transition">
            <div className="w-12 h-12 rounded-2xl bg-blue-600/20 text-blue-400 flex items-center justify-center mb-6">
              <Zap size={24} />
            </div>
            <h3 className="text-lg font-bold text-white mb-3">Chiffrage & IA Vocale</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Dictez vos notes après intervention : l'IA génère automatiquement le devis chiffré basé sur votre catalogue et vos tarifs.
            </p>
          </div>

          <div className="bg-slate-800/50 border border-slate-700/80 rounded-3xl p-8 hover:border-blue-500/50 transition">
            <div className="w-12 h-12 rounded-2xl bg-indigo-600/20 text-indigo-400 flex items-center justify-center mb-6">
              <Calendar size={24} />
            </div>
            <h3 className="text-lg font-bold text-white mb-3">Planning & Tournées</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Organisez vos chantiers et dépannages urgents avec navigation GPS intégrée et suivi des statuts en temps réel.
            </p>
          </div>

          <div className="bg-slate-800/50 border border-slate-700/80 rounded-3xl p-8 hover:border-blue-500/50 transition">
            <div className="w-12 h-12 rounded-2xl bg-emerald-600/20 text-emerald-400 flex items-center justify-center mb-6">
              <ShieldCheck size={24} />
            </div>
            <h3 className="text-lg font-bold text-white mb-3">Trésorerie & TVA</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Suivi automatique des marges, synthèses de TVA par taux (10%, 20%, 5.5%) et relances factures impayées en 1 clic.
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800 py-8 text-center text-xs text-slate-500">
        <p>&copy; {currentYear} ArtisanFlow AI. Tous droits réservés. L'outil ultime des artisans du BTP.</p>
      </footer>
    </div>
  );
}
