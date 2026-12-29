"use client";
import React, { useState, useEffect } from "react";
import Link from "next/link";
import {
  Wrench, Sparkles, ShieldCheck, ArrowRight, Zap, FileText,
  CheckCircle2, Mic, TrendingUp, Clock, Smartphone, Send,
  Building2, Calculator, Star, Check, XCircle, Award, ChevronRight,
  Flame, Lock, FileSignature, BellRing, Coins, HelpCircle
} from "lucide-react";

export default function Home() {
  const [mounted, setMounted] = useState(false);
  const [weeklyQuotes, setWeeklyQuotes] = useState(4);
  const [hourlyRate, setHourlyRate] = useState(65);
  const [selectedTrade, setSelectedTrade] = useState("plomberie");

  useEffect(() => {
    setMounted(true);
  }, []);

  // Calculs dynamiques du simulateur
  const hoursSavedPerMonth = weeklyQuotes * 1.5 * 4; // ~1h30 gagnée par devis
  const moneyGainedPerMonth = hoursSavedPerMonth * hourlyRate;
  const quotesSignedFasterRate = 3; // 3x plus vite

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-blue-600 selection:text-white antialiased overflow-x-hidden">
      
      {/* 1. TOP BANNER DE CONFORMITÉ 2026 */}
      <aside aria-label="Annonce légale" className="bg-gradient-to-r from-blue-900/60 via-indigo-900/60 to-blue-900/60 border-b border-blue-500/20 py-2 px-4 text-center text-xs font-semibold text-blue-200">
        <span className="inline-flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          Conforme Loi BTP France & Réforme Facturation Électronique Factur-X 2026 • TVA 5.5%, 10% & 20%
        </span>
      </aside>

      {/* 2. HEADER NAVIGATION */}
      <header className="sticky top-0 z-50 backdrop-blur-xl bg-slate-950/80 border-b border-slate-800/80 transition-all">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-3 group">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-blue-700 flex items-center justify-center text-white shadow-lg shadow-blue-500/25 group-hover:scale-105 transition">
              <Wrench className="w-5 h-5" />
            </div>
            <span className="font-black text-xl tracking-tight text-white">
              ArtisanFlow <span className="text-blue-500">AI</span>
            </span>
          </Link>

          <nav className="hidden md:flex items-center gap-8 text-sm font-semibold text-slate-300">
            <a href="#fonctionnalites" className="hover:text-white transition">Fonctionnalités</a>
            <a href="#simulateur" className="hover:text-white transition">Simulateur de Gain</a>
            <a href="#comparatif" className="hover:text-white transition">Pourquoi nous</a>
            <a href="#faq" className="hover:text-white transition">FAQ</a>
          </nav>

          <div className="flex items-center gap-3 sm:gap-4">
            <Link
              href="/login"
              className="text-sm font-bold text-slate-300 hover:text-white transition px-3 sm:px-4 py-2"
            >
              Connexion
            </Link>
            <Link
              href="/register"
              className="px-4 sm:px-5 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-xs sm:text-sm font-black rounded-xl shadow-lg shadow-blue-600/30 hover:shadow-blue-500/50 transition-all flex items-center gap-2 group"
            >
              <span>Essai Gratuit</span>
              <ArrowRight size={16} className="group-hover:translate-x-1 transition" />
            </Link>
          </div>
        </div>
      </header>

      {/* 3. HERO SECTION HAUTE CONVERSION */}
      <section className="relative pt-16 pb-24 lg:pt-24 lg:pb-32 overflow-hidden">
        {/* Glow Effects */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[350px] bg-blue-600/15 rounded-full blur-[120px] pointer-events-none"></div>
        <div className="absolute top-1/3 left-1/4 w-[300px] h-[250px] bg-indigo-600/10 rounded-full blur-[100px] pointer-events-none"></div>

        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 text-center relative z-10">
          
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-slate-900 border border-slate-700/80 text-blue-400 text-xs font-bold uppercase tracking-wider mb-8 shadow-inner">
            <Sparkles size={14} className="text-blue-400" />
            <span>L'OS Administratif & Financier dopé à l'IA pour Artisans du BTP</span>
          </div>

          <h1 className="text-4xl sm:text-6xl lg:text-7xl font-black text-white tracking-tight leading-[1.1] mb-8">
            Vos soirées ne sont plus faites pour taper des devis.
            <br />
            <span className="bg-gradient-to-r from-blue-400 via-indigo-300 to-blue-500 bg-clip-text text-transparent">
              Dictez. Signez. Encaissez.
            </span>
          </h1>

          <p className="text-lg sm:text-xl text-slate-300 max-w-3xl mx-auto font-normal leading-relaxed mb-10">
            Parlez dans votre camionnette en sortant de chantier ou prenez en photo un carnet de notes.
            L'IA extrait vos fournitures, calcule vos marges, génère le devis BTP aux normes et le fait signer en ligne à votre client en 30 secondes.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-14">
            <Link
              href="/register"
              className="w-full sm:w-auto px-8 py-4 bg-blue-600 hover:bg-blue-500 text-white text-base font-black rounded-2xl shadow-xl shadow-blue-600/30 hover:scale-[1.02] transition-all flex items-center justify-center gap-3"
            >
              <span>Créer mon espace BTP gratuit</span>
              <ArrowRight size={20} />
            </Link>
            <a
              href="#simulateur"
              className="w-full sm:w-auto px-8 py-4 bg-slate-900 hover:bg-slate-800 text-slate-200 border border-slate-800 text-base font-bold rounded-2xl transition flex items-center justify-center gap-2"
            >
              <Calculator size={18} className="text-blue-400" />
              <span>Calculer mon gain de temps</span>
            </a>
          </div>

          {/* Badges de confiance */}
          <div className="flex flex-wrap items-center justify-center gap-6 sm:gap-10 text-xs font-bold text-slate-400 pt-4 border-t border-slate-800/80">
            <div className="flex items-center gap-2">
              <CheckCircle2 size={16} className="text-emerald-400" />
              <span>100% Gratuit sans CB</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 size={16} className="text-emerald-400" />
              <span>Conforme BTP France 2026</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 size={16} className="text-emerald-400" />
              <span>Prêt en 30 secondes chrono</span>
            </div>
          </div>

        </div>

        {/* HERO INTERACTIVE WORKSPACE PREVIEW MOCKUP */}
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 mt-16 relative">
          <div className="relative rounded-3xl bg-slate-900/90 border border-slate-800 shadow-2xl shadow-blue-950/60 p-4 sm:p-6 backdrop-blur-xl">
            
            {/* Top Window Bar */}
            <div className="flex items-center justify-between pb-4 border-b border-slate-800 mb-6">
              <div className="flex items-center gap-2">
                <span className="w-3 h-3 rounded-full bg-rose-500/80"></span>
                <span className="w-3 h-3 rounded-full bg-amber-500/80"></span>
                <span className="w-3 h-3 rounded-full bg-emerald-500/80"></span>
                <span className="text-xs font-mono text-slate-500 ml-2">artisanflow-ai.fr/workspace</span>
              </div>
              <div className="flex items-center gap-2 text-xs font-bold text-emerald-400 bg-emerald-950/60 border border-emerald-800/80 px-3 py-1 rounded-full">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                <span>IA BTP Connectée & Prête</span>
              </div>
            </div>

            {/* Simulated Voice to Quote Pipeline */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Step 1: Voice Note */}
              <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-2 text-blue-400 text-xs font-black uppercase mb-3">
                    <Mic size={14} />
                    <span>1. Dictée vocale ou Photo</span>
                  </div>
                  <div className="p-3 bg-slate-900 rounded-xl border border-slate-800 text-xs text-slate-300 font-mono italic leading-relaxed">
                    "Remplacement chauffe-eau 200L Atlantic chez M. Dupont au 12 rue de la Paix, prévoir 3h de main d'œuvre et groupe de sécurité neuf..."
                  </div>
                </div>
                <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-400">
                  <span>Audio capté à 17h42</span>
                  <span className="text-emerald-400 font-bold">100% retranscrit</span>
                </div>
              </div>

              {/* Step 2: Instant Calculation */}
              <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-2 text-indigo-400 text-xs font-black uppercase mb-3">
                    <TrendingUp size={14} />
                    <span>2. Chiffrage BTP & Marge Brute</span>
                  </div>
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between p-2 bg-slate-900/90 rounded-lg">
                      <span className="text-slate-300">Chauffe-eau 200L Stéatite</span>
                      <span className="font-bold text-white">680.00 € HT</span>
                    </div>
                    <div className="flex justify-between p-2 bg-slate-900/90 rounded-lg">
                      <span className="text-slate-300">Groupe sécurité + siphon</span>
                      <span className="font-bold text-white">45.00 € HT</span>
                    </div>
                    <div className="flex justify-between p-2 bg-slate-900/90 rounded-lg">
                      <span className="text-slate-300">Pose & Raccordements (3h)</span>
                      <span className="font-bold text-white">195.00 € HT</span>
                    </div>
                  </div>
                </div>
                <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs font-bold">
                  <span className="text-slate-400">Marge brute estimée :</span>
                  <span className="text-emerald-400 bg-emerald-950/60 px-2.5 py-0.5 rounded-full border border-emerald-800">42% (386 €)</span>
                </div>
              </div>

              {/* Step 3: Signature & Cash */}
              <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-2 text-emerald-400 text-xs font-black uppercase mb-3">
                    <FileSignature size={14} />
                    <span>3. Signature Client & Relance</span>
                  </div>
                  <div className="p-3 bg-emerald-950/20 border border-emerald-800/40 rounded-xl space-y-2 text-xs">
                    <div className="flex items-center justify-between text-slate-300">
                      <span>Total TTC (TVA 10%) :</span>
                      <span className="text-sm font-black text-white">1 012.00 €</span>
                    </div>
                    <div className="p-2 bg-emerald-950/40 border border-emerald-600/30 rounded-lg text-emerald-300 text-center font-bold">
                      ✓ Signé en ligne sur mobile (M. Dupont)
                    </div>
                    <div className="text-[11px] text-slate-400 text-center">
                      ⚡ Relances stoppées automatiquement
                    </div>
                  </div>
                </div>
                <div className="mt-4 pt-3 border-t border-slate-800/80">
                  <Link
                    href="/register"
                    className="w-full py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-xl flex items-center justify-center gap-1.5 transition"
                  >
                    <span>Tester avec mon premier devis</span>
                    <ChevronRight size={14} />
                  </Link>
                </div>
              </div>

            </div>

          </div>
        </div>

      </section>

      {/* 4. LE BENTO GRID BTP DES 4 PILIERS DE CROISSANCE */}
      <section id="fonctionnalites" className="py-24 bg-slate-900/50 border-y border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="text-center max-w-3xl mx-auto mb-16">
            <h2 className="text-xs font-bold text-blue-400 uppercase tracking-widest mb-3">
              Fonctionnalités Métier BTP
            </h2>
            <p className="text-3xl sm:text-5xl font-black text-white tracking-tight">
              Tout ce dont un artisan a besoin. Rien de superflu.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            
            {/* Carte 1 */}
            <div className="p-8 rounded-3xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-2xl bg-blue-600/20 text-blue-400 flex items-center justify-center font-bold mb-6">
                  <Mic size={24} />
                </div>
                <h3 className="text-xl font-bold text-white mb-2">Ingestion Vocale & Scans Carnet</h3>
                <p className="text-sm text-slate-400 leading-relaxed">
                  Dictez vos chantiers sur la route ou photographiez votre carnet d'intervention papier. L'IA structure les lignes de devis automatiquement.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-slate-800 text-xs text-blue-400 font-bold flex items-center gap-1">
                <span>0 saisie manuelle laborieuse</span>
              </div>
            </div>

            {/* Carte 2 */}
            <div className="p-8 rounded-3xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-2xl bg-indigo-600/20 text-indigo-400 flex items-center justify-center font-bold mb-6">
                  <TrendingUp size={24} />
                </div>
                <h3 className="text-xl font-bold text-white mb-2">Contrôle de Marge & Rentabilité</h3>
                <p className="text-sm text-slate-400 leading-relaxed">
                  Visualisez en temps réel votre marge brute en euros et en pourcentage sur chaque prestation avant même d'envoyer le devis. Ne vendez plus à perte.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-slate-800 text-xs text-indigo-400 font-bold flex items-center gap-1">
                <span>Protection immédiate de vos bénéfices</span>
              </div>
            </div>

            {/* Carte 3 */}
            <div className="p-8 rounded-3xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-2xl bg-emerald-600/20 text-emerald-400 flex items-center justify-center font-bold mb-6">
                  <Smartphone size={24} />
                </div>
                <h3 className="text-xl font-bold text-white mb-2">Signature Tactile Instantanée</h3>
                <p className="text-sm text-slate-400 leading-relaxed">
                  Votre client reçoit un lien direct sur son smartphone, signe avec son doigt et télécharge son devis officiel scellé en PDF.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-slate-800 text-xs text-emerald-400 font-bold flex items-center gap-1">
                <span>Devis signés 3x plus vite</span>
              </div>
            </div>

            {/* Carte 4 */}
            <div className="p-8 rounded-3xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-2xl bg-amber-600/20 text-amber-400 flex items-center justify-center font-bold mb-6">
                  <BellRing size={24} />
                </div>
                <h3 className="text-xl font-bold text-white mb-2">Relances avec Disjoncteur Manuel</h3>
                <p className="text-sm text-slate-400 leading-relaxed">
                  Les relances par email sont envoyées poliment. Vous gardez un interrupteur manuel « Stopper » à tout moment pour préserver vos relations clients.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-slate-800 text-xs text-amber-400 font-bold flex items-center gap-1">
                <span>0 impayé oublié, 0 harcèlement</span>
              </div>
            </div>

            {/* Carte 5 */}
            <div className="p-8 rounded-3xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-2xl bg-purple-600/20 text-purple-400 flex items-center justify-center font-bold mb-6">
                  <Building2 size={24} />
                </div>
                <h3 className="text-xl font-bold text-white mb-2">Conformité Fiscale BTP France</h3>
                <p className="text-sm text-slate-400 leading-relaxed">
                  Gestion automatique de la TVA rénovation 10%, isolation 5.5%, autoliquidation sous-traitance et mentions légales de médiation obligatoires.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-slate-800 text-xs text-purple-400 font-bold flex items-center gap-1">
                <span>100% blindé juridiquement</span>
              </div>
            </div>

            {/* Carte 6 - CTA Bento */}
            <div className="p-8 rounded-3xl bg-gradient-to-br from-blue-900/80 to-blue-950 border border-blue-500/40 flex flex-col justify-between">
              <div>
                <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-500/20 text-blue-300 text-xs font-bold mb-6">
                  <Flame size={14} className="text-blue-400" />
                  <span>Offre de Lancement 2026</span>
                </div>
                <h3 className="text-2xl font-black text-white mb-2">Testez sur votre prochain chantier</h3>
                <p className="text-sm text-blue-200/80 leading-relaxed">
                  Rejoignez les artisans qui ont déjà divisé leur temps administratif par 4.
                </p>
              </div>
              <Link
                href="/register"
                className="mt-6 py-3.5 px-6 bg-white hover:bg-slate-100 text-blue-950 font-black text-sm rounded-xl text-center shadow-lg transition"
              >
                Créer mon compte en 30s
              </Link>
            </div>

          </div>

        </div>
      </section>

      {/* 5. SIMULATEUR DE ROI INTERACTIF BTP */}
      <section id="simulateur" className="py-24 relative overflow-hidden">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="p-8 sm:p-12 rounded-3xl bg-slate-900 border border-slate-800 shadow-2xl">
            <div className="text-center max-w-2xl mx-auto mb-10">
              <span className="text-xs font-bold text-emerald-400 uppercase tracking-widest">
                Simulateur de Gain Personnalisé
              </span>
              <h2 className="text-2xl sm:text-4xl font-black text-white mt-2">
                Combien d'heures et d'argent perdez-vous chaque mois ?
              </h2>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 items-center">
              
              {/* Sliders */}
              <div className="space-y-6">
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <label htmlFor="range-quotes" className="text-sm font-bold text-slate-300">Devis rédigés par semaine :</label>
                    <span className="text-base font-black text-blue-400 bg-blue-950/80 px-3 py-1 rounded-lg border border-blue-800">
                      {weeklyQuotes} devis / sem
                    </span>
                  </div>
                  <input
                    id="range-quotes"
                    type="range"
                    min="1"
                    max="15"
                    value={weeklyQuotes}
                    onChange={(e) => setWeeklyQuotes(parseInt(e.target.value))}
                    className="w-full h-2.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-blue-500"
                  />
                </div>

                <div>
                  <div className="flex justify-between items-center mb-2">
                    <label htmlFor="range-rate" className="text-sm font-bold text-slate-300">Votre taux horaire moyen (HT) :</label>
                    <span className="text-base font-black text-indigo-400 bg-indigo-950/80 px-3 py-1 rounded-lg border border-indigo-800">
                      {hourlyRate} € / heure
                    </span>
                  </div>
                  <input
                    id="range-rate"
                    type="range"
                    min="40"
                    max="120"
                    step="5"
                    value={hourlyRate}
                    onChange={(e) => setHourlyRate(parseInt(e.target.value))}
                    className="w-full h-2.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-indigo-500"
                  />
                </div>

                <p className="text-xs text-slate-400 italic">
                  * Basé sur une moyenne constatée de 1h30 passée par devis (recherche prix, calculs, relances, facturation).
                </p>
              </div>

              {/* Résultat psychologique */}
              <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-950 to-slate-900 border border-slate-800 flex flex-col justify-between text-center space-y-6">
                <div>
                  <span className="text-xs font-bold text-slate-400 uppercase">Gain mensuel estimé avec ArtisanFlow</span>
                  <div className="text-4xl sm:text-5xl font-black text-emerald-400 mt-2">
                    +{hoursSavedPerMonth} heures
                  </div>
                  <p className="text-xs text-slate-400 mt-1">
                    Soit <span className="font-bold text-white">~{Math.round(hoursSavedPerMonth / 4)}h de libre chaque week-end</span>
                  </p>
                </div>

                <div className="pt-4 border-t border-slate-800/80">
                  <span className="text-xs font-bold text-slate-400 uppercase">Valeur de production récupérée</span>
                  <div className="text-3xl font-black text-white mt-1">
                    {moneyGainedPerMonth.toLocaleString("fr-FR")} € HT / mois
                  </div>
                </div>

                <Link
                  href="/register"
                  className="w-full py-3 bg-emerald-600 hover:bg-emerald-500 text-white font-black text-sm rounded-xl transition shadow-lg shadow-emerald-900/40"
                >
                  Récupérer ce temps dès aujourd'hui
                </Link>
              </div>

            </div>

          </div>

        </div>
      </section>

      {/* 6. TABLEAU COMPARATIF : AVANT vs AVEC ARTISANFLOW AI */}
      <section id="comparatif" className="py-24 bg-slate-900/40 border-t border-slate-800">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="text-center max-w-2xl mx-auto mb-16">
            <h2 className="text-xs font-bold text-blue-400 uppercase tracking-widest mb-3">
              Le Choc des Méthodes
            </h2>
            <p className="text-3xl sm:text-4xl font-black text-white">
              Pourquoi l'ancienne méthode vous coûte cher
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            
            {/* L'Ancienne méthode */}
            <div className="p-8 rounded-3xl bg-slate-900/80 border border-rose-900/30 space-y-4">
              <div className="flex items-center gap-2 text-rose-400 font-bold text-sm uppercase">
                <XCircle size={18} />
                <span>L'ancienne méthode (Excel, Word, Papier)</span>
              </div>
              <ul className="space-y-3 text-sm text-slate-400">
                <li className="flex items-start gap-2.5">
                  <span className="text-rose-500 font-bold mt-0.5">✕</span>
                  <span>Soirées entières passées devant un PC après 8h sur le chantier</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="text-rose-500 font-bold mt-0.5">✕</span>
                  <span>Oublis fréquents de fournitures, marges sous-évaluées</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="text-rose-500 font-bold mt-0.5">✕</span>
                  <span>Impression papier, scan ou attente de signature par courrier</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="text-rose-500 font-bold mt-0.5">✕</span>
                  <span>Gêne à relancer les clients pour réclamer le paiement</span>
                </li>
              </ul>
            </div>

            {/* La méthode ArtisanFlow AI */}
            <div className="p-8 rounded-3xl bg-blue-950/30 border border-blue-500/40 space-y-4 shadow-xl shadow-blue-950/50">
              <div className="flex items-center gap-2 text-blue-400 font-bold text-sm uppercase">
                <CheckCircle2 size={18} className="text-emerald-400" />
                <span>Avec ArtisanFlow AI</span>
              </div>
              <ul className="space-y-3 text-sm text-slate-200">
                <li className="flex items-start gap-2.5">
                  <span className="text-emerald-400 font-bold mt-0.5">✓</span>
                  <span>Devis dicté et généré en 30 secondes chrono depuis votre fourgon</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="text-emerald-400 font-bold mt-0.5">✓</span>
                  <span>Marge brute calculée en temps réel avec alerte de rentabilité</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="text-emerald-400 font-bold mt-0.5">✓</span>
                  <span>Signature tactile sur smartphone client dès la fin de visite</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="text-emerald-400 font-bold mt-0.5">✓</span>
                  <span>Relances automatiques polies avec arrêt dès signature</span>
                </li>
              </ul>
            </div>

          </div>

        </div>
      </section>

      {/* 7. FAQ DE RÉASSURANCE BTP */}
      <section id="faq" className="py-24 border-t border-slate-800">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="text-center mb-16">
            <h2 className="text-xs font-bold text-blue-400 uppercase tracking-widest mb-3">
              Foire Aux Questions
            </h2>
            <p className="text-3xl font-black text-white">
              Questions fréquentes des artisans
            </p>
          </div>

          <div className="space-y-4">
            
            <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
              <h3 className="text-base font-bold text-white mb-2 flex items-center gap-2">
                <HelpCircle size={18} className="text-blue-400" />
                <span>Est-ce facile à utiliser pour un artisan peu à l'aise avec l'informatique ?</span>
              </h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Oui, à 100%. ArtisanFlow AI a été pensé pour le terrain : vous n'avez pas besoin de taper au clavier. Vous appuyez sur le micro, vous parlez comme à un collègue, et l'application s'occupe de toute la mise en page.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
              <h3 className="text-base font-bold text-white mb-2 flex items-center gap-2">
                <HelpCircle size={18} className="text-blue-400" />
                <span>Mes devis sont-ils conformes à la législation française et à la réforme 2026 ?</span>
              </h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Absolument. Vos devis et factures intègrent toutes les mentions obligatoires : SIRET, assurance décennale, taux de TVA légaux (5.5%, 10%, 20%), médiateur de la consommation et le format Factur-X requis pour la réforme fiscale.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
              <h3 className="text-base font-bold text-white mb-2 flex items-center gap-2">
                <HelpCircle size={18} className="text-blue-400" />
                <span>La signature en ligne est-elle juridiquement valable en France ?</span>
              </h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Oui. La signature électronique horodatée avec preuve d'acceptation et nom du signataire est reconnue conforme au Code Civil et au règlement européen eIDAS.
              </p>
            </div>

          </div>

        </div>
      </section>

      {/* 8. FOOTER FINAL CTA */}
      <section className="py-20 bg-gradient-to-b from-slate-950 to-blue-950/40 border-t border-slate-800 text-center">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl sm:text-5xl font-black text-white tracking-tight mb-6">
            Prêt à récupérer 5 heures par semaine ?
          </h2>
          <p className="text-slate-300 text-base max-w-2xl mx-auto mb-8">
            Créez votre espace gratuitement en 30 secondes. Sans carte bancaire, sans engagement.
          </p>
          <Link
            href="/register"
            className="inline-flex items-center gap-3 px-8 py-4 bg-blue-600 hover:bg-blue-500 text-white font-black text-base rounded-2xl shadow-xl shadow-blue-600/30 hover:scale-105 transition"
          >
            <span>Commencer maintenant</span>
            <ArrowRight size={20} />
          </Link>
        </div>
      </section>

      {/* FOOTER LÉGAL */}
      <footer className="border-t border-slate-800/80 py-8 bg-slate-950 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <span className="font-bold text-slate-300">ArtisanFlow AI</span>
            <span>• Conçu pour les artisans du bâtiment en France</span>
          </div>
          <div>
            <span>© {mounted ? new Date().getFullYear() : 2026} ArtisanFlow AI. Tous droits réservés.</span>
          </div>
        </div>
      </footer>

    </div>
  );
}
