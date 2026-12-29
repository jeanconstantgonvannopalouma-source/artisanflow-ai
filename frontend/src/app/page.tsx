"use client";
import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import {
  Wrench, Sparkles, ShieldCheck, ArrowRight, Zap, FileText,
  CheckCircle2, Mic, TrendingUp, Clock, Smartphone, Send,
  Building2, Calculator, Star, Check, XCircle, Award, ChevronRight,
  Flame, Lock, FileSignature, BellRing, Coins, HelpCircle,
  Play, RotateCcw, Volume2, CheckCheck, Compass, AlertTriangle,
  Layers, HardHat, Eye, RefreshCw
} from "lucide-react";

// Démos interactives par corps d'état
const TRADES_DEMO = {
  plomberie: {
    label: "Plomberie & Chauffage",
    icon: "🚰",
    audioText: "Remplacement chauffe-eau 200L Atlantic stéatite chez M. Dupont au 12 rue de la Paix, prévoir 3h de main d'œuvre, groupe de sécurité neuf et raccordements cuivre.",
    client: "M. Marc DUPONT",
    address: "12 rue de la Paix, 75002 Paris",
    items: [
      { title: "Chauffe-eau 200L Stéatite Atlantic", qty: "1 u", pu: "680.00 €", total: "680.00 €", cost: "390.00 €" },
      { title: "Groupe de sécurité droit NF + Siphon", qty: "1 u", pu: "48.00 €", total: "48.00 €", cost: "18.00 €" },
      { title: "Dépose ancien cumulus et évacuation", qty: "1 forfait", pu: "85.00 €", total: "85.00 €", cost: "20.00 €" },
      { title: "Pose, raccordements & mise en service (3h)", qty: "3 h", pu: "65.00 €", total: "195.00 €", cost: "60.00 €" }
    ],
    totalHT: "1 008.00 €",
    vatRate: "10%",
    totalTTC: "1 108.80 €",
    marginPercent: "51%",
    marginEuro: "520.00 €"
  },
  electricite: {
    label: "Électricité Générale",
    icon: "⚡",
    audioText: "Rénovation tableau électrique Schneider 3 rangées chez Mme Valérie Petit, passage de 4 disjoncteurs divisionnaires et remplacement de 6 prises Legrand dans la cuisine.",
    client: "Mme Valérie PETIT",
    address: "8 avenue des Tilleuls, 69006 Lyon",
    items: [
      { title: "Tableau électrique nu 3 rangées 39 modules", qty: "1 u", pu: "115.00 €", total: "115.00 €", cost: "45.00 €" },
      { title: "Disjoncteurs différentiels 40A 30mA Type A/AC", qty: "3 u", pu: "68.00 €", total: "204.00 €", cost: "85.00 €" },
      { title: "Prises de courant Legrand Dooxie encastrées", qty: "6 u", pu: "24.00 €", total: "144.00 €", cost: "36.00 €" },
      { title: "Câblage, repérage, mise aux normes & tests", qty: "5 h", pu: "68.00 €", total: "340.00 €", cost: "80.00 €" }
    ],
    totalHT: "803.00 €",
    vatRate: "10%",
    totalTTC: "883.30 €",
    marginPercent: "48%",
    marginEuro: "387.00 €"
  },
  renovation: {
    label: "Maçonnerie & Rénovation",
    icon: "🧱",
    audioText: "Ouverture mur porteur salon 3m20 avec pose IPN 180 chez M. et Mme Laurent, étaiement lourd, évacuation 2m3 de gravats et habillage placoplâtre.",
    client: "M. & Mme LAURENT",
    address: "24 allée du Parc, 33000 Bordeaux",
    items: [
      { title: "Étaiement renforcé de plancher haut & sécurité", qty: "1 forfait", pu: "450.00 €", total: "450.00 €", cost: "120.00 €" },
      { title: "Démolition mur porteur et découpe soignée", qty: "1 forfait", pu: "980.00 €", total: "980.00 €", cost: "300.00 €" },
      { title: "Fourniture et pose poutre acier IPN 180 (3.5m)", qty: "1 u", pu: "1 250.00 €", total: "1 250.00 €", cost: "520.00 €" },
      { title: "Évacuation gravats en déchetterie agréée", qty: "1 forfait", pu: "320.00 €", total: "320.00 €", cost: "110.00 €" }
    ],
    totalHT: "3 000.00 €",
    vatRate: "10%",
    totalTTC: "3 300.00 €",
    marginPercent: "45%",
    marginEuro: "1 350.00 €"
  }
};

export default function Home() {
  const [mounted, setMounted] = useState(false);
  const [activeTrade, setActiveTrade] = useState<keyof typeof TRADES_DEMO>("plomberie");
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const [typedText, setTypedText] = useState("");
  
  // Signature Pad State
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [hasSigned, setHasSigned] = useState(false);

  // ROI Slider State
  const [weeklyQuotes, setWeeklyQuotes] = useState(4);
  const [hourlyRate, setHourlyRate] = useState(65);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Simulation dictée audio au changement de métier
  useEffect(() => {
    const fullText = TRADES_DEMO[activeTrade].audioText;
    setTypedText("");
    setIsPlayingAudio(true);
    let index = 0;
    const interval = setInterval(() => {
      if (index < fullText.length) {
        setTypedText(fullText.slice(0, index + 2));
        index += 2;
      } else {
        clearInterval(interval);
        setIsPlayingAudio(false);
      }
    }, 25);
    return () => clearInterval(interval);
  }, [activeTrade]);

  // Gestion de la signature tactile
  const startDrawing = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.lineWidth = 3;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#2563eb";
    const rect = canvas.getBoundingClientRect();
    const x = ("touches" in e) ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = ("touches" in e) ? e.touches[0].clientY - rect.top : e.clientY - rect.top;
    ctx.beginPath();
    ctx.moveTo(x, y);
    setIsDrawing(true);
  };

  const draw = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    const x = ("touches" in e) ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = ("touches" in e) ? e.touches[0].clientY - rect.top : e.clientY - rect.top;
    ctx.lineTo(x, y);
    ctx.stroke();
    setHasSigned(true);
  };

  const stopDrawing = () => {
    setIsDrawing(false);
  };

  const clearSignature = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setHasSigned(false);
  };

  const currentTradeData = TRADES_DEMO[activeTrade];

  // Calculs dynamiques du simulateur
  const hoursSavedPerMonth = weeklyQuotes * 1.5 * 4;
  const moneyGainedPerMonth = hoursSavedPerMonth * hourlyRate;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-blue-600 selection:text-white antialiased overflow-x-hidden">
      
      {/* 1. TOP BANNER RADAR BTP 2026 */}
      <aside aria-label="Annonce légale" className="relative z-50 bg-gradient-to-r from-blue-950 via-slate-900 to-blue-950 border-b border-blue-500/30 py-2.5 px-4 text-center text-xs font-semibold text-blue-200">
        <div className="max-w-7xl mx-auto flex items-center justify-center gap-2 flex-wrap">
          <span className="flex h-2 w-2 relative">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
          </span>
          <span className="font-bold text-white">Prêt pour la Réforme Fiscale 2026 :</span>
          <span>Devis & Factures Factur-X certifiés, TVA 5.5% / 10% / 20%, décennale et mentions légales BTP automatiques.</span>
        </div>
      </aside>

      {/* 2. HEADER NAVIGATION ULTRA GLOW */}
      <header className="sticky top-0 z-50 backdrop-blur-2xl bg-slate-950/85 border-b border-slate-800/80 transition-all">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-3 group">
            <div className="relative">
              <div className="absolute -inset-1 rounded-xl bg-blue-600/40 blur-sm group-hover:bg-blue-500/60 transition"></div>
              <div className="relative w-11 h-11 rounded-xl bg-gradient-to-br from-blue-500 via-blue-600 to-indigo-700 flex items-center justify-center text-white shadow-xl shadow-blue-600/30">
                <HardHat className="w-6 h-6" />
              </div>
            </div>
            <div>
              <span className="font-black text-2xl tracking-tight text-white flex items-center gap-1.5">
                ArtisanFlow <span className="bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent">AI</span>
              </span>
              <span className="block text-[10px] font-bold text-slate-400 uppercase tracking-widest -mt-1">
                L'OS des Artisans du Bâtiment
              </span>
            </div>
          </Link>

          <nav className="hidden lg:flex items-center gap-8 text-sm font-semibold text-slate-300">
            <a href="#simulateur-live" className="hover:text-blue-400 transition flex items-center gap-1.5">
              <Sparkles size={15} className="text-blue-400" />
              <span>Démonstrateur IA</span>
            </a>
            <a href="#signature-tactile" className="hover:text-blue-400 transition">Signature Directe</a>
            <a href="#simulateur" className="hover:text-blue-400 transition">Calculateur de Gain</a>
            <a href="#faq" className="hover:text-blue-400 transition">FAQ Métier</a>
          </nav>

          <div className="flex items-center gap-3 sm:gap-4">
            <Link
              href="/login"
              className="text-sm font-bold text-slate-300 hover:text-white transition px-4 py-2 rounded-xl hover:bg-slate-900"
            >
              Connexion
            </Link>
            <Link
              href="/register"
              className="relative group px-5 py-2.5 rounded-xl font-black text-sm text-white overflow-hidden shadow-xl shadow-blue-600/25 transition-all hover:scale-105"
            >
              <div className="absolute inset-0 bg-gradient-to-r from-blue-600 via-indigo-600 to-blue-600 animate-gradient"></div>
              <span className="relative flex items-center gap-2">
                <span>Créer mon compte</span>
                <ArrowRight size={16} className="group-hover:translate-x-1 transition" />
              </span>
            </Link>
          </div>
        </div>
      </header>

      {/* 3. HERO SECTION : L'EFFET CHOC VISUEL */}
      <section className="relative pt-16 pb-20 lg:pt-24 lg:pb-32 overflow-hidden">
        {/* Lignes de repères Blueprint / BTP */}
        <div className="absolute inset-0 bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:24px_24px] opacity-40 pointer-events-none"></div>
        
        {/* Cercles de lumière volumétrique */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[400px] bg-gradient-to-tr from-blue-600/20 via-indigo-600/15 to-emerald-500/10 rounded-full blur-[140px] pointer-events-none"></div>

        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 text-center relative z-10">
          
          <div className="inline-flex items-center gap-2.5 px-4 py-2 rounded-full bg-slate-900/90 border border-blue-500/30 text-blue-400 text-xs font-bold uppercase tracking-wider mb-8 shadow-xl shadow-blue-950/50 backdrop-blur-md">
            <span className="w-2 h-2 rounded-full bg-blue-400 animate-ping"></span>
            <span>Finie la double journée sur ordinateur à 20h</span>
          </div>

          <h1 className="text-4xl sm:text-6xl lg:text-7xl font-black text-white tracking-tight leading-[1.08] mb-8">
            Dictez votre chantier en 20 secondes.
            <br />
            <span className="bg-gradient-to-r from-blue-400 via-emerald-300 to-indigo-400 bg-clip-text text-transparent">
              Le devis officiel est chiffré, signé et encaissé.
            </span>
          </h1>

          <p className="text-lg sm:text-xl text-slate-300 max-w-3xl mx-auto font-normal leading-relaxed mb-10">
            Parlez dans votre camionnette en sortant de visite. L'intelligence artificielle d'ArtisanFlow extrait les fournitures, calcule vos marges, génère le PDF aux normes BTP et le fait signer au client sur son smartphone.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-14">
            <Link
              href="/register"
              className="w-full sm:w-auto px-9 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-base font-black rounded-2xl shadow-2xl shadow-blue-600/40 hover:scale-[1.02] transition-all flex items-center justify-center gap-3"
            >
              <span>Démarrer sans carte bancaire</span>
              <ArrowRight size={20} />
            </Link>
            <a
              href="#simulateur-live"
              className="w-full sm:w-auto px-8 py-4 bg-slate-900/80 hover:bg-slate-800 text-slate-200 border border-slate-700/80 text-base font-bold rounded-2xl transition flex items-center justify-center gap-2.5 backdrop-blur-md"
            >
              <Eye size={18} className="text-blue-400" />
              <span>Voir la démonstration en direct</span>
            </a>
          </div>

          {/* Micro-preuves de réassurance */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-left max-w-4xl mx-auto pt-6 border-t border-slate-800/80">
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/60">
              <div className="text-emerald-400 font-black text-lg">30 sec</div>
              <div className="text-xs text-slate-400">Temps moyen par devis</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/60">
              <div className="text-blue-400 font-black text-lg">+5 heures</div>
              <div className="text-xs text-slate-400">De libre chaque semaine</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/60">
              <div className="text-indigo-400 font-black text-lg">0 % impayé</div>
              <div className="text-xs text-slate-400">Relances douces auto</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/60">
              <div className="text-purple-400 font-black text-lg">100 % Légal</div>
              <div className="text-xs text-slate-400">Factur-X & Décennale</div>
            </div>
          </div>

        </div>
      </section>

      {/* 4. LE DÉMONSTRATEUR INTERACTIF EN DIRECT (CERVEAU EN ÉVEIL) */}
      <section id="simulateur-live" className="py-20 relative bg-slate-900/60 border-y border-slate-800">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="text-center max-w-3xl mx-auto mb-10">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-blue-950 border border-blue-800 text-blue-300 text-xs font-bold uppercase tracking-wider mb-4">
              <Sparkles size={14} className="text-blue-400" />
              <span>Interactif • Choisissez votre métier ci-dessous</span>
            </div>
            <h2 className="text-3xl sm:text-5xl font-black text-white tracking-tight">
              Regardez la magie opérer en direct
            </h2>
            <p className="text-slate-400 text-sm mt-3">
              Cliquez sur un corps de métier pour simuler une note vocale enregistrée sur le chantier.
            </p>
          </div>

          {/* Switcher de corps de métier */}
          <div className="flex flex-wrap items-center justify-center gap-3 mb-8">
            {(Object.keys(TRADES_DEMO) as Array<keyof typeof TRADES_DEMO>).map((key) => {
              const trade = TRADES_DEMO[key];
              const isSelected = activeTrade === key;
              return (
                <button
                  key={key}
                  onClick={() => setActiveTrade(key)}
                  className={`px-5 py-3 rounded-2xl font-bold text-sm transition-all flex items-center gap-2.5 cursor-pointer ${
                    isSelected
                      ? "bg-blue-600 text-white shadow-xl shadow-blue-600/40 ring-2 ring-blue-400 scale-105"
                      : "bg-slate-900 text-slate-400 hover:text-white border border-slate-800 hover:bg-slate-850"
                  }`}
                >
                  <span className="text-base">{trade.icon}</span>
                  <span>{trade.label}</span>
                </button>
              );
            })}
          </div>

          {/* L'Écran du Studio IA BTP */}
          <div className="rounded-3xl bg-slate-950 border border-slate-800 shadow-2xl p-6 sm:p-8 relative overflow-hidden">
            
            {/* Onde audio animée */}
            <div className="p-4 rounded-2xl bg-slate-900/90 border border-slate-800 mb-6 flex flex-col sm:flex-row items-center justify-between gap-4">
              <div className="flex items-center gap-3 w-full sm:w-auto">
                <div className="w-12 h-12 rounded-xl bg-rose-600/20 text-rose-500 flex items-center justify-center font-bold shrink-0 animate-pulse">
                  <Mic size={24} />
                </div>
                <div>
                  <div className="text-xs font-black text-rose-400 uppercase tracking-wider flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping"></span>
                    <span>Dictée vocale en cours d'analyse</span>
                  </div>
                  <div className="text-sm font-mono text-slate-200 mt-1 italic line-clamp-2">
                    "{typedText}"
                    {isPlayingAudio && <span className="inline-block w-2 h-4 bg-blue-500 ml-1 animate-pulse"></span>}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-1.5 shrink-0">
                {[12, 28, 18, 36, 24, 40, 16, 32, 20, 38, 14, 26, 34, 18, 22].map((height, i) => (
                  <div
                    key={i}
                    className="w-1 bg-gradient-to-t from-blue-500 to-indigo-400 rounded-full transition-all duration-150"
                    style={{
                      height: isPlayingAudio ? `${Math.max(6, Math.sin(Date.now() / 200 + i) * height + 10)}px` : "6px",
                      opacity: isPlayingAudio ? 1 : 0.3
                    }}
                  ></div>
                ))}
              </div>
            </div>

            {/* Le Devis Chiffré en Sortie */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Lignes du devis */}
              <div className="lg:col-span-2 space-y-3">
                <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                  <span className="text-xs font-bold text-slate-400 uppercase">Prestations & Matériaux Détectés</span>
                  <span className="text-xs font-bold text-emerald-400">{currentTradeData.client}</span>
                </div>

                <div className="space-y-2">
                  {currentTradeData.items.map((item, idx) => (
                    <div
                      key={idx}
                      className="p-3.5 rounded-xl bg-slate-900 border border-slate-800/80 flex items-center justify-between gap-4 text-xs hover:border-slate-700 transition"
                    >
                      <div className="space-y-0.5">
                        <div className="font-bold text-white flex items-center gap-2">
                          <CheckCircle2 size={14} className="text-blue-400 shrink-0" />
                          <span>{item.title}</span>
                        </div>
                        <div className="text-[11px] text-slate-400">
                          Quantité : <span className="text-slate-300 font-semibold">{item.qty}</span> • Prix unit. HT : <span className="text-slate-300 font-semibold">{item.pu}</span>
                        </div>
                      </div>
                      <div className="text-right shrink-0">
                        <div className="font-mono font-bold text-white text-sm">{item.total}</div>
                        <div className="text-[10px] text-slate-400">Coût: {item.cost}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Panneau de Rentabilité & Marge Brute */}
              <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900 via-slate-900 to-blue-950/40 border border-blue-500/30 flex flex-col justify-between space-y-6">
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <span className="text-xs font-bold text-slate-400 uppercase">Analyse Financière</span>
                    <span className="text-xs font-bold text-emerald-400 bg-emerald-950/80 px-2 py-0.5 rounded border border-emerald-800">Rentable</span>
                  </div>

                  <div className="space-y-3 text-xs">
                    <div className="flex justify-between text-slate-300">
                      <span>Total HT :</span>
                      <span className="font-mono font-bold text-white">{currentTradeData.totalHT}</span>
                    </div>
                    <div className="flex justify-between text-slate-300">
                      <span>TVA BTP ({currentTradeData.vatRate}) :</span>
                      <span className="font-mono font-bold text-white">{(parseFloat(currentTradeData.totalHT) * 0.1).toFixed(2)} €</span>
                    </div>
                    <div className="flex justify-between text-base font-black text-white pt-2 border-t border-slate-800">
                      <span>Total TTC :</span>
                      <span className="font-mono text-blue-400">{currentTradeData.totalTTC}</span>
                    </div>
                  </div>

                  <div className="mt-6 p-3 rounded-xl bg-slate-950 border border-slate-800 text-xs space-y-1.5">
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Marge Brute estimée :</span>
                      <span className="font-black text-emerald-400 text-sm">{currentTradeData.marginPercent}</span>
                    </div>
                    <div className="flex justify-between items-center text-[11px]">
                      <span className="text-slate-400">Bénéfice net chantier :</span>
                      <span className="font-bold text-white">+{currentTradeData.marginEuro}</span>
                    </div>
                  </div>
                </div>

                <Link
                  href="/register"
                  className="w-full py-3 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-xl text-center transition flex items-center justify-center gap-2 shadow-lg shadow-blue-600/30"
                >
                  <span>Créer ce devis gratuitement</span>
                  <ArrowRight size={14} />
                </Link>
              </div>

            </div>

          </div>

        </div>
      </section>

      {/* 5. LE PAVÉ DE SIGNATURE TACTILE INTERACTIF */}
      <section id="signature-tactile" className="py-24 relative overflow-hidden">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            
            {/* Explications psychologiques */}
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-950/80 border border-emerald-800 text-emerald-400 text-xs font-bold uppercase tracking-wider">
                <FileSignature size={14} />
                <span>Signature Électronique eIDAS France</span>
              </div>

              <h2 className="text-3xl sm:text-5xl font-black text-white tracking-tight leading-tight">
                Faites signer vos devis sur le smartphone du client avant de repartir.
              </h2>

              <p className="text-slate-300 text-base leading-relaxed">
                Plus besoin d'attendre qu'un client imprime, scanne ou "ait le temps de regarder ce week-end".
                À la fin de la visite, envoyez-lui son lien sécurisé : il signe avec son doigt en 5 secondes.
              </p>

              <div className="space-y-3 pt-2">
                <div className="flex items-center gap-3 text-sm font-semibold text-slate-200">
                  <div className="w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center shrink-0">
                    <Check size={14} />
                  </div>
                  <span>Horodatage légal et valeur juridique certifiée</span>
                </div>
                <div className="flex items-center gap-3 text-sm font-semibold text-slate-200">
                  <div className="w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center shrink-0">
                    <Check size={14} />
                  </div>
                  <span>Arrêt automatique instantané des emails de relance</span>
                </div>
                <div className="flex items-center gap-3 text-sm font-semibold text-slate-200">
                  <div className="w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center shrink-0">
                    <Check size={14} />
                  </div>
                  <span>Notification SMS & Email sur votre téléphone</span>
                </div>
              </div>
            </div>

            {/* Widget Interactif de Signature Tactile */}
            <div className="p-6 sm:p-8 rounded-3xl bg-slate-900 border border-slate-800 shadow-2xl relative">
              <div className="flex items-center justify-between pb-4 border-b border-slate-800 mb-4">
                <div>
                  <span className="text-xs font-bold text-slate-400 uppercase">Testez la signature en direct</span>
                  <div className="text-sm font-bold text-white">Devis BTP #2026-084 • 1 108.80 € TTC</div>
                </div>
                <button
                  onClick={clearSignature}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-300 flex items-center gap-1.5 transition"
                >
                  <RotateCcw size={12} />
                  <span>Effacer</span>
                </button>
              </div>

              {/* Canvas Interactif */}
              <div className="relative rounded-2xl border-2 border-dashed border-slate-700 bg-slate-950 p-2 overflow-hidden">
                <canvas
                  ref={canvasRef}
                  width={460}
                  height={180}
                  onMouseDown={startDrawing}
                  onMouseMove={draw}
                  onMouseUp={stopDrawing}
                  onMouseLeave={stopDrawing}
                  onTouchStart={startDrawing}
                  onTouchMove={draw}
                  onTouchEnd={stopDrawing}
                  className="w-full h-44 cursor-crosshair touch-none"
                />
                {!hasSigned && (
                  <div className="absolute inset-0 flex items-center justify-center pointer-events-none text-slate-500 text-xs font-semibold">
                    ✍️ Dessinez votre signature ici avec votre souris ou doigt
                  </div>
                )}
              </div>

              {/* Message de confirmation dynamique */}
              <div className="mt-4 pt-4 border-t border-slate-800 flex items-center justify-between">
                <div className="text-xs">
                  {hasSigned ? (
                    <span className="text-emerald-400 font-bold flex items-center gap-1.5 animate-pulse">
                      <CheckCircle2 size={16} /> Devis validé • Acompte 30% débloqué
                    </span>
                  ) : (
                    <span className="text-slate-400">En attente de signature...</span>
                  )}
                </div>
                <Link
                  href="/register"
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-xl transition shadow-lg shadow-emerald-950"
                >
                  Activer pour mes clients
                </Link>
              </div>
            </div>

          </div>

        </div>
      </section>

      {/* 6. SIMULATEUR DE ROI INTERACTIF BTP */}
      <section id="simulateur" className="py-24 bg-slate-900/40 border-t border-slate-800 relative">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="p-8 sm:p-12 rounded-3xl bg-slate-900 border border-slate-800 shadow-2xl">
            <div className="text-center max-w-2xl mx-auto mb-10">
              <span className="text-xs font-bold text-emerald-400 uppercase tracking-widest">
                Calculateur de Gain Immédiat
              </span>
              <h2 className="text-2xl sm:text-4xl font-black text-white mt-2">
                Combien d'heures et d'argent récupérez-vous chaque mois ?
              </h2>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 items-center">
              
              <div className="space-y-6">
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <label htmlFor="range-quotes-2" className="text-sm font-bold text-slate-300">Devis rédigés par semaine :</label>
                    <span className="text-base font-black text-blue-400 bg-blue-950/80 px-3 py-1 rounded-lg border border-blue-800">
                      {weeklyQuotes} devis / sem
                    </span>
                  </div>
                  <input
                    id="range-quotes-2"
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
                    <label htmlFor="range-rate-2" className="text-sm font-bold text-slate-300">Votre taux horaire moyen (HT) :</label>
                    <span className="text-base font-black text-indigo-400 bg-indigo-950/80 px-3 py-1 rounded-lg border border-indigo-800">
                      {hourlyRate} € / heure
                    </span>
                  </div>
                  <input
                    id="range-rate-2"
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

              <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-950 to-slate-900 border border-slate-800 flex flex-col justify-between text-center space-y-6">
                <div>
                  <span className="text-xs font-bold text-slate-400 uppercase">Temps libre récupéré</span>
                  <div className="text-4xl sm:text-5xl font-black text-emerald-400 mt-2">
                    +{hoursSavedPerMonth} heures / mois
                  </div>
                  <p className="text-xs text-slate-400 mt-1">
                    Soit <span className="font-bold text-white">~{Math.round(hoursSavedPerMonth / 4)}h de repos chaque week-end</span>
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

      {/* 7. FAQ BTP */}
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
                <HelpCircle size={18} className="text-blue-400 shrink-0" />
                <span>Est-ce facile pour un artisan qui n'aime pas l'informatique ?</span>
              </h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Oui, à 100%. ArtisanFlow AI a été pensé pour le terrain : vous n'avez pas besoin de taper au clavier. Vous appuyez sur le micro, vous parlez comme à un collègue, et l'application s'occupe de toute la mise en page.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
              <h3 className="text-base font-bold text-white mb-2 flex items-center gap-2">
                <HelpCircle size={18} className="text-blue-400 shrink-0" />
                <span>Mes devis sont-ils conformes à la législation française et à la réforme 2026 ?</span>
              </h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Absolument. Vos devis et factures intègrent toutes les mentions obligatoires : SIRET, assurance décennale, taux de TVA légaux (5.5%, 10%, 20%), médiateur de la consommation et le format Factur-X requis pour la réforme fiscale.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
              <h3 className="text-base font-bold text-white mb-2 flex items-center gap-2">
                <HelpCircle size={18} className="text-blue-400 shrink-0" />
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
            Prêt à récupérer vos soirées ?
          </h2>
          <p className="text-slate-300 text-base max-w-2xl mx-auto mb-8">
            Créez votre espace gratuitement en 30 secondes. Sans carte bancaire, sans engagement.
          </p>
          <Link
            href="/register"
            className="inline-flex items-center gap-3 px-9 py-4 bg-blue-600 hover:bg-blue-500 text-white font-black text-base rounded-2xl shadow-xl shadow-blue-600/30 hover:scale-105 transition"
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
