"use client";
import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import GuestQuoteGenerator from "@/components/GuestQuoteGenerator";
import {
  Sparkles, ArrowRight, Zap, CheckCircle2, Mic, TrendingUp,
  Clock, Smartphone, Send, Building2, Calculator, Star, Check,
  XCircle, Award, ChevronRight, Flame, Lock, FileSignature,
  BellRing, Coins, HelpCircle, Play, RotateCcw, Volume2,
  CheckCheck, Compass, AlertTriangle, Layers, HardHat, Eye,
  RefreshCw, Radio, Cpu, ShieldAlert, BadgeCheck, FileCheck2,
  ScanLine, Gauge, Activity, ArrowUpRight
} from "lucide-react";

// Démos interactives par corps d'état calibrées 2027
const COCKPIT_TRADES = {
  plomberie: {
    label: "Génie Climatique & Plomberie",
    tag: "Chantier Résidentiel",
    icon: "🚰",
    audioPrompt: "Remplacement PAC air-eau 11kW et ballon thermodynamique 200L chez M. Dupont au 12 rue de la Paix. Prévoir 14h de pose, liaison frigorifique 15m, désembouage circuit et mise en service certifiée RGE.",
    client: "M. Marc DUPONT",
    address: "12 rue de la Paix, 75002 Paris",
    items: [
      { code: "PAC-11KW", title: "Pompe à Chaleur Air/Eau Duo 11 kW R32", qty: "1 u", pu: "7 850.00 €", total: "7 850.00 €", cost: "5 200.00 €" },
      { code: "LIAIS-FRIGO", title: "Liaison frigorifique calorifugée 3/8-5/8 (15m)", qty: "1 u", pu: "340.00 €", total: "340.00 €", cost: "140.00 €" },
      { code: "DESEMB-CIRCUIT", title: "Désembouage hydrodynamique circuit radiateurs", qty: "1 forfait", pu: "580.00 €", total: "580.00 €", cost: "110.00 €" },
      { code: "POSE-MOUVRE", title: "Pose, raccordements hydrauliques & mise en service (14h)", qty: "14 h", pu: "72.00 €", total: "1 008.00 €", cost: "350.00 €" }
    ],
    totalHT: "9 778.00 €",
    vatRate: "5.5% (Rénov. Énergétique)",
    vatAmount: "537.79 €",
    totalTTC: "10 315.79 €",
    marginPercent: "41%",
    marginEuro: "3 978.00 €",
    acompte: "3 094.74 €"
  },
  electricite: {
    label: "Électricité & Domotique",
    tag: "Tertiaire / Rénov",
    icon: "⚡",
    audioPrompt: "Rénovation complète armoire Schneider 4 rangées chez Cabinet Médical Dr. Leroy, passage de 8 circuits dédiés, parafoudre obligatoire Type 2 et 12 blocs secours LED autonomes.",
    client: "Dr. Thomas LEROY",
    address: "45 avenue Foch, 69006 Lyon",
    items: [
      { code: "ARM-SCHN-72M", title: "Armoire Resi9 4 rangées 72 modules étanche", qty: "1 u", pu: "280.00 €", total: "280.00 €", cost: "110.00 €" },
      { code: "PARAF-T2", title: "Parafoudre monobloc Type 2 autoprotégé 20kA", qty: "1 u", pu: "195.00 €", total: "195.00 €", cost: "75.00 €" },
      { code: "BAES-LED", title: "Blocs Autonomes Éclairage Sécurité BAES LED NF", qty: "12 u", pu: "65.00 €", total: "780.00 €", cost: "240.00 €" },
      { code: "CAB-TEST-NORM", title: "Tirage lignes, repérage numérique & tests Consuel (12h)", qty: "12 h", pu: "70.00 €", total: "840.00 €", cost: "240.00 €" }
    ],
    totalHT: "2 095.00 €",
    vatRate: "10% (Rénovation)",
    vatAmount: "209.50 €",
    totalTTC: "2 304.50 €",
    marginPercent: "49%",
    marginEuro: "1 430.00 €",
    acompte: "691.35 €"
  },
  gros_oeuvre: {
    label: "Maçonnerie & Gros Œuvre",
    tag: "Structure Lourde",
    icon: "🧱",
    audioPrompt: "Création trémie d'escalier béton armé 2m40 sur 1m10 chez M. et Mme Morel avec renfort poutre HEB 200, étaiement lourd hydraulique, évacuation gravats et reprise plâtrerie.",
    client: "M. & Mme MOREL",
    address: "18 allée des Pins, 33000 Bordeaux",
    items: [
      { code: "ETAI-LOURD", title: "Étaiement lourd hydraulique & protection site", qty: "1 forfait", pu: "750.00 €", total: "750.00 €", cost: "180.00 €" },
      { code: "DECOUPE-DALLE", title: "Découpe dalle béton armé au diamant 25cm", qty: "1 forfait", pu: "1 450.00 €", total: "1 450.00 €", cost: "420.00 €" },
      { code: "POUTRE-HEB", title: "Poutre acier galvanisé HEB 200 (4.20m) scellée", qty: "1 u", pu: "1 850.00 €", total: "1 850.00 €", cost: "780.00 €" },
      { code: "EVAC-GRAVATS", title: "Évacuation gravats et valorisation filière agréée", qty: "3 m³", pu: "160.00 €", total: "480.00 €", cost: "150.00 €" }
    ],
    totalHT: "4 530.00 €",
    vatRate: "10% (Structure BTP)",
    vatAmount: "453.00 €",
    totalTTC: "4 983.00 €",
    marginPercent: "46%",
    marginEuro: "3 000.00 €",
    acompte: "1 494.90 €"
  }
};

export default function Home() {
  const [mounted, setMounted] = useState(false);
  const [selectedTrade, setSelectedTrade] = useState<keyof typeof COCKPIT_TRADES>("plomberie");
  const [typedPrompt, setTypedPrompt] = useState("");
  const [isSynthesizing, setIsSynthesizing] = useState(false);
  const [activeTab, setActiveTab] = useState<"devis" | "marge" | "facturx">("devis");

  // Audio Canvas Waveform Reference
  const audioCanvasRef = useRef<HTMLCanvasElement | null>(null);

  // Tactile Signature Pad
  const signatureCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isSigning, setIsSigning] = useState(false);
  const [signatureDone, setSignatureDone] = useState(false);

  // ROI Engine
  const [weeklyQuotesCount, setWeeklyQuotesCount] = useState(5);
  const [artisanRate, setArtisanRate] = useState(70);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Synthèse vocale live tapeur
  useEffect(() => {
    const targetText = COCKPIT_TRADES[selectedTrade].audioPrompt;
    setTypedPrompt("");
    setIsSynthesizing(true);
    let charIndex = 0;
    const interval = setInterval(() => {
      if (charIndex < targetText.length) {
        setTypedPrompt(targetText.slice(0, charIndex + 2));
        charIndex += 2;
      } else {
        clearInterval(interval);
        setIsSynthesizing(false);
      }
    }, 20);
    return () => clearInterval(interval);
  }, [selectedTrade]);

  // Audio visualizer loop
  useEffect(() => {
    const canvas = audioCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    let animationFrameId: number;
    let phase = 0;

    const renderWave = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const width = canvas.width;
      const height = canvas.height;
      const centerY = height / 2;

      ctx.lineWidth = 2.5;
      ctx.strokeStyle = isSynthesizing ? "#38bdf8" : "#22c55e";
      ctx.beginPath();

      for (let x = 0; x < width; x++) {
        const freq = isSynthesizing ? 0.08 : 0.02;
        const amp = isSynthesizing ? Math.sin(x * 0.04 + phase) * 16 + Math.cos(x * 0.02) * 8 : 4;
        const y = centerY + Math.sin(x * freq + phase) * amp;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      phase += isSynthesizing ? 0.25 : 0.05;
      animationFrameId = requestAnimationFrame(renderWave);
    };

    renderWave();
    return () => cancelAnimationFrame(animationFrameId);
  }, [isSynthesizing]);

  // Signature Draw Handlers
  const startSign = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    const canvas = signatureCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.lineWidth = 3.5;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#38bdf8";
    const rect = canvas.getBoundingClientRect();
    const x = ("touches" in e) ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = ("touches" in e) ? e.touches[0].clientY - rect.top : e.clientY - rect.top;
    ctx.beginPath();
    ctx.moveTo(x, y);
    setIsSigning(true);
  };

  const drawSign = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    if (!isSigning) return;
    const canvas = signatureCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    const x = ("touches" in e) ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = ("touches" in e) ? e.touches[0].clientY - rect.top : e.clientY - rect.top;
    ctx.lineTo(x, y);
    ctx.stroke();
    setSignatureDone(true);
  };

  const stopSign = () => setIsSigning(false);

  const resetSign = () => {
    const canvas = signatureCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setSignatureDone(false);
  };

  const currentTrade = COCKPIT_TRADES[selectedTrade];

  // ROI Math
  const monthlyHoursSaved = weeklyQuotesCount * 1.5 * 4;
  const monthlyRevenueRecovered = monthlyHoursSaved * artisanRate;

  return (
    <div className="min-h-screen bg-[#020617] text-slate-100 font-sans selection:bg-cyan-500 selection:text-black antialiased overflow-x-hidden">
      
      {/* 1. HUD RADAR DES NORMES 2027 */}
      <aside aria-label="Annonce légale" className="relative z-50 bg-gradient-to-r from-slate-950 via-cyan-950/40 to-slate-950 border-b border-cyan-500/30 py-2.5 px-4 text-xs font-semibold text-cyan-200">
        <div className="max-w-7xl mx-auto flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-2.5">
            <span className="flex h-2 w-2 relative">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-cyan-500"></span>
            </span>
            <span className="font-black uppercase tracking-wider text-cyan-400 bg-cyan-950/80 px-2 py-0.5 rounded border border-cyan-800">
              Standard 2027
            </span>
            <span>Facturation Électronique Factur-X certifiée • Calcul automatique TVA BTP & Décennale</span>
          </div>
          <div className="hidden md:flex items-center gap-4 text-[11px] text-slate-400">
            <span>Latence IA : <strong className="text-emerald-400 font-mono">180ms</strong></span>
            <span>Sécurité : <strong className="text-cyan-400 font-mono">eIDAS France</strong></span>
          </div>
        </div>
      </aside>

      {/* 2. GLASS HEADER DE HAUTE PRÉCISION */}
      <header className="sticky top-0 z-50 backdrop-blur-2xl bg-[#020617]/85 border-b border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-3.5 group">
            <div className="relative">
              <div className="absolute -inset-1.5 rounded-2xl bg-gradient-to-r from-cyan-500 to-blue-600 opacity-50 blur-md group-hover:opacity-100 transition duration-300"></div>
              <div className="relative w-12 h-12 rounded-2xl bg-gradient-to-br from-slate-900 to-slate-950 border border-cyan-500/40 flex items-center justify-center text-cyan-400 shadow-2xl">
                <HardHat className="w-6 h-6 animate-pulse" />
              </div>
            </div>
            <div>
              <span className="font-black text-2xl tracking-tight text-white flex items-center gap-1.5">
                ArtisanFlow <span className="bg-gradient-to-r from-cyan-400 via-blue-400 to-indigo-400 bg-clip-text text-transparent">AI</span>
              </span>
              <span className="block text-[10px] font-black text-slate-400 uppercase tracking-widest -mt-1">
                L'OS Neural BTP • 2027 Edition
              </span>
            </div>
          </Link>

          <nav className="hidden lg:flex items-center gap-8 text-xs font-bold text-slate-300 uppercase tracking-wider">
            <a href="#cockpit" className="hover:text-cyan-400 transition flex items-center gap-1.5">
              <Activity size={14} className="text-cyan-400" />
              <span>Cockpit Chantier</span>
            </a>
            <a href="#signature" className="hover:text-cyan-400 transition">Signature eIDAS</a>
            <a href="#roi" className="hover:text-cyan-400 transition">Simulateur Rentabilité</a>
            <a href="#faq" className="hover:text-cyan-400 transition">Conformité 2027</a>
          </nav>

          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="text-xs font-bold text-slate-300 hover:text-white transition px-4 py-2.5 rounded-xl hover:bg-slate-900 border border-transparent hover:border-slate-800"
            >
              Connexion
            </Link>
            <Link
              href="/register"
              className="relative group px-5 py-2.5 rounded-xl font-black text-xs uppercase tracking-wider text-black bg-gradient-to-r from-cyan-400 via-emerald-400 to-cyan-400 hover:opacity-95 shadow-xl shadow-cyan-500/20 transition-all hover:scale-105"
            >
              <span>Accès Espace BTP</span>
            </Link>
          </div>
        </div>
      </header>

      {/* 3. HERO : L'AVÈNEMENT DU BTP 2027 */}
      <section className="relative pt-16 pb-24 lg:pt-24 lg:pb-36 overflow-hidden">
        {/* Grille Blueprint Futuriste */}
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#0f172a_1px,transparent_1px),linear-gradient(to_bottom,#0f172a_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] opacity-40"></div>
        
        {/* Halo Quantique */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[850px] h-[450px] bg-gradient-to-tr from-cyan-600/20 via-blue-600/15 to-emerald-500/10 rounded-full blur-[150px] pointer-events-none"></div>

        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 text-center relative z-10">
          
          <div className="inline-flex items-center gap-3 px-5 py-2 rounded-full bg-slate-900/90 border border-cyan-500/40 text-cyan-300 text-xs font-black uppercase tracking-widest mb-8 shadow-2xl backdrop-blur-xl">
            <Radio size={14} className="text-cyan-400 animate-pulse" />
            <span>2027 : La Fin du BTP à l'ancienne</span>
          </div>

          <h1 className="text-4xl sm:text-6xl lg:text-7xl font-black text-white tracking-tight leading-[1.05] mb-8">
            Les artisans d'élite ne passent plus
            <br />
            <span className="bg-gradient-to-r from-cyan-400 via-blue-300 to-emerald-400 bg-clip-text text-transparent">
              leurs dimanches à taper des devis.
            </span>
          </h1>

          <p className="text-lg sm:text-xl text-slate-300 max-w-3xl mx-auto font-normal leading-relaxed mb-12">
            Parlez 20 secondes dans votre fourgon en sortant du chantier. L'IA extrait vos bordereaux de prix, verrouille votre marge brute, scelle le devis certifié Factur-X 2027 et déclenche l'acompte par signature mobile.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
            <Link
              href="/register"
              className="w-full sm:w-auto px-10 py-4.5 bg-gradient-to-r from-cyan-400 to-blue-500 hover:from-cyan-300 hover:to-blue-400 text-slate-950 text-sm font-black uppercase tracking-wider rounded-2xl shadow-2xl shadow-cyan-500/30 hover:scale-[1.02] transition-all flex items-center justify-center gap-3"
            >
              <span>Créer mon OS BTP en 30 secondes</span>
              <ArrowRight size={18} />
            </Link>
            <a
              href="#cockpit"
              className="w-full sm:w-auto px-8 py-4.5 bg-slate-900/90 hover:bg-slate-800 text-slate-200 border border-slate-700/80 text-sm font-bold rounded-2xl transition flex items-center justify-center gap-2.5 backdrop-blur-xl"
            >
              <Cpu size={18} className="text-cyan-400" />
              <span>Tester le Cockpit Vocal ci-dessous</span>
            </a>
          </div>

          {/* 4 Compteurs Télémétriques */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-left max-w-4xl mx-auto pt-8 border-t border-slate-800/80">
            <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-md">
              <div className="text-cyan-400 font-black text-2xl font-mono">20 sec</div>
              <div className="text-[11px] text-slate-400 font-semibold uppercase mt-0.5">Dictée → Devis Chiffré</div>
            </div>
            <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-md">
              <div className="text-emerald-400 font-black text-2xl font-mono">+6 h / sem</div>
              <div className="text-[11px] text-slate-400 font-semibold uppercase mt-0.5">De Week-End Récupéré</div>
            </div>
            <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-md">
              <div className="text-indigo-400 font-black text-2xl font-mono">100 % Scellé</div>
              <div className="text-[11px] text-slate-400 font-semibold uppercase mt-0.5">Factur-X 2027 & eIDAS</div>
            </div>
            <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-md">
              <div className="text-amber-400 font-black text-2xl font-mono">0 Impayé</div>
              <div className="text-[11px] text-slate-400 font-semibold uppercase mt-0.5">Disjoncteur Anti-Friction</div>
            </div>
          </div>

        </div>
      </section>

      {/* 4. LE COCKPIT VOCAL BTP INTERACTIF EN DIRECT */}
      <section id="cockpit" className="py-24 relative bg-slate-950/80 border-y border-slate-800">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="text-center max-w-3xl mx-auto mb-12">
            <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-cyan-950/80 border border-cyan-800 text-cyan-300 text-xs font-black uppercase tracking-widest mb-4">
              <Cpu size={14} className="text-cyan-400 animate-spin" />
              <span>Studio d'Ingestion Vocale • Version 2027</span>
            </div>
            <h2 className="text-3xl sm:text-5xl font-black text-white tracking-tight">
              Prenez les commandes du Cockpit
            </h2>
            <p className="text-slate-400 text-sm mt-3">
              Sélectionnez une spécialité pour écouter la note vocale et voir l'IA structurer les marges et le Factur-X en direct.
            </p>
          </div>

          {/* Sélecteur de Spécialités BTP */}
          <div className="flex flex-wrap items-center justify-center gap-3 mb-8">
            {(Object.keys(COCKPIT_TRADES) as Array<keyof typeof COCKPIT_TRADES>).map((key) => {
              const trade = COCKPIT_TRADES[key];
              const isSelected = selectedTrade === key;
              return (
                <button
                  key={key}
                  onClick={() => setSelectedTrade(key)}
                  className={`px-6 py-3.5 rounded-2xl font-bold text-xs uppercase tracking-wider transition-all flex items-center gap-3 cursor-pointer ${
                    isSelected
                      ? "bg-cyan-500 text-slate-950 font-black shadow-xl shadow-cyan-500/30 scale-105"
                      : "bg-slate-900 text-slate-400 hover:text-white border border-slate-800 hover:bg-slate-850"
                  }`}
                >
                  <span className="text-base">{trade.icon}</span>
                  <span>{trade.label}</span>
                  <span className="text-[10px] opacity-70 bg-black/20 px-2 py-0.5 rounded">{trade.tag}</span>
                </button>
              );
            })}
          </div>

          {/* L'Écran Holographique du Cockpit */}
          <div className="rounded-3xl bg-slate-900/90 border border-cyan-500/30 shadow-2xl p-6 sm:p-8 relative overflow-hidden backdrop-blur-2xl">
            
            {/* Visualiseur de Fréquence Audio & Retranscription */}
            <div className="p-5 rounded-2xl bg-slate-950/90 border border-slate-800 mb-6 flex flex-col md:flex-row items-center justify-between gap-5">
              <div className="flex items-center gap-4 w-full md:w-2/3">
                <div className="w-14 h-14 rounded-2xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 flex items-center justify-center font-bold shrink-0">
                  <Mic size={26} className={isSynthesizing ? "animate-pulse text-cyan-400" : "text-emerald-400"} />
                </div>
                <div className="space-y-1">
                  <div className="text-[11px] font-black text-cyan-400 uppercase tracking-widest flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping"></span>
                    <span>Analyse Vocale & Ingestion Sémantique</span>
                  </div>
                  <div className="text-xs font-mono text-slate-200 italic line-clamp-2 leading-relaxed">
                    "{typedPrompt}"
                    {isSynthesizing && <span className="inline-block w-2 h-3.5 bg-cyan-400 ml-1 animate-pulse"></span>}
                  </div>
                </div>
              </div>

              {/* Waveform Canvas */}
              <div className="w-full md:w-1/3 flex flex-col items-end">
                <canvas
                  ref={audioCanvasRef}
                  width={280}
                  height={50}
                  className="w-full h-12 rounded-xl bg-slate-900/90 border border-slate-800"
                />
                <span className="text-[10px] font-mono text-slate-500 mt-1">16kHz PCM • BTP Neural Filter 2027</span>
              </div>
            </div>

            {/* Onglets de Télémétrie */}
            <div className="flex items-center gap-2 mb-4 border-b border-slate-800 pb-3">
              <button
                onClick={() => setActiveTab("devis")}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold transition ${activeTab === "devis" ? "bg-cyan-500 text-slate-950 font-black" : "text-slate-400 hover:text-white"}`}
              >
                1. Bordereau & Devis Chiffré
              </button>
              <button
                onClick={() => setActiveTab("marge")}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold transition ${activeTab === "marge" ? "bg-cyan-500 text-slate-950 font-black" : "text-slate-400 hover:text-white"}`}
              >
                2. Télémétrie de Marge Brute
              </button>
              <button
                onClick={() => setActiveTab("facturx")}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold transition ${activeTab === "facturx" ? "bg-cyan-500 text-slate-950 font-black" : "text-slate-400 hover:text-white"}`}
              >
                3. Certificat Factur-X 2027
              </button>
            </div>

            {/* Corps du Devis */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Lignes Chiffrées */}
              <div className="lg:col-span-2 space-y-2.5">
                {currentTrade.items.map((it, idx) => (
                  <div
                    key={idx}
                    className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800/80 flex items-center justify-between gap-4 text-xs hover:border-cyan-500/40 transition"
                  >
                    <div className="space-y-0.5">
                      <div className="font-bold text-white flex items-center gap-2">
                        <span className="font-mono text-[10px] text-cyan-400 bg-cyan-950 px-1.5 py-0.5 rounded border border-cyan-800">{it.code}</span>
                        <span>{it.title}</span>
                      </div>
                      <div className="text-[11px] text-slate-400">
                        Quantité : <strong className="text-slate-200">{it.qty}</strong> • Prix Unit. : <strong className="text-slate-200">{it.pu}</strong>
                      </div>
                    </div>
                    <div className="text-right shrink-0">
                      <div className="font-mono font-bold text-white text-sm">{it.total}</div>
                      <div className="text-[10px] text-slate-500 font-mono">Déboursé: {it.cost}</div>
                    </div>
                  </div>
                ))}
              </div>

              {/* Synthèse Financière & Encaissement */}
              <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-950 to-cyan-950/30 border border-cyan-500/30 flex flex-col justify-between space-y-6">
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <span className="text-[11px] font-black text-cyan-400 uppercase tracking-widest">Synthèse 2027</span>
                    <span className="text-[11px] font-bold text-emerald-400 bg-emerald-950/80 px-2 py-0.5 rounded border border-emerald-800">Conforme RGE</span>
                  </div>

                  <div className="space-y-2.5 text-xs">
                    <div className="flex justify-between text-slate-300">
                      <span>Total HT :</span>
                      <span className="font-mono font-bold text-white">{currentTrade.totalHT}</span>
                    </div>
                    <div className="flex justify-between text-slate-300">
                      <span>TVA ({currentTrade.vatRate}) :</span>
                      <span className="font-mono font-bold text-white">{currentTrade.vatAmount}</span>
                    </div>
                    <div className="flex justify-between text-base font-black text-white pt-2 border-t border-slate-800">
                      <span>Total TTC :</span>
                      <span className="font-mono text-cyan-400">{currentTrade.totalTTC}</span>
                    </div>
                  </div>

                  <div className="mt-5 p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs space-y-1.5">
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Marge Brute BTP :</span>
                      <span className="font-black text-emerald-400 text-sm font-mono">{currentTrade.marginPercent} (+{currentTrade.marginEuro})</span>
                    </div>
                    <div className="flex justify-between items-center text-[11px]">
                      <span className="text-slate-400">Acompte à la signature :</span>
                      <span className="font-mono font-bold text-cyan-300">{currentTrade.acompte} (30%)</span>
                    </div>
                  </div>
                </div>

                <Link
                  href="/register"
                  className="w-full py-3 bg-gradient-to-r from-cyan-400 to-blue-500 hover:opacity-95 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl text-center transition shadow-lg shadow-cyan-500/20"
                >
                  Générer ce devis en 1 clic
                </Link>
              </div>

            </div>

          </div>

        </div>
      </section>

      {/* 5. LE LABORATOIRE DE SIGNATURE TACTILE EIDAS */}
      <section id="signature" className="py-24 relative overflow-hidden">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-950/80 border border-emerald-800 text-emerald-400 text-xs font-black uppercase tracking-widest">
                <FileSignature size={14} />
                <span>Signature eIDAS • Norme France 2027</span>
              </div>

              <h2 className="text-3xl sm:text-5xl font-black text-white tracking-tight leading-tight">
                Faites signer au doigt sur smartphone avant de quitter le chantier.
              </h2>

              <p className="text-slate-300 text-base leading-relaxed">
                N'attendez plus que vos clients « aient le temps d'imprimer ce week-end ».
                Dès la fin de votre visite technique, envoyez le lien sécurisé. Votre client signe sur son écran : le devis est scellé, l'acompte de 30% est débloqué et les relances s'arrêtent net.
              </p>

              <div className="space-y-3 pt-2">
                <div className="flex items-center gap-3 text-xs font-bold text-slate-200 uppercase tracking-wider">
                  <BadgeCheck size={18} className="text-cyan-400 shrink-0" />
                  <span>Horodatage cryptographique certifié & valeur juridique pleine</span>
                </div>
                <div className="flex items-center gap-3 text-xs font-bold text-slate-200 uppercase tracking-wider">
                  <BadgeCheck size={18} className="text-cyan-400 shrink-0" />
                  <span>Arrêt automatique instantané des emails de relance</span>
                </div>
                <div className="flex items-center gap-3 text-xs font-bold text-slate-200 uppercase tracking-wider">
                  <BadgeCheck size={18} className="text-cyan-400 shrink-0" />
                  <span>Notification instantanée sur votre smartphone d'artisan</span>
                </div>
              </div>
            </div>

            {/* Canvas de Signature Tactile Directe */}
            <div className="p-6 sm:p-8 rounded-3xl bg-slate-900 border border-slate-800 shadow-2xl relative">
              <div className="flex items-center justify-between pb-4 border-b border-slate-800 mb-4">
                <div>
                  <span className="text-[10px] font-black text-cyan-400 uppercase tracking-widest">Signature Directe Client</span>
                  <div className="text-sm font-bold text-white">Devis #2027-048 • M. Dupont ({currentTrade.totalTTC})</div>
                </div>
                <button
                  onClick={resetSign}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-300 flex items-center gap-1.5 transition cursor-pointer"
                >
                  <RotateCcw size={12} />
                  <span>Effacer</span>
                </button>
              </div>

              <div className="relative rounded-2xl border-2 border-dashed border-cyan-500/40 bg-slate-950 p-2 overflow-hidden">
                <canvas
                  ref={signatureCanvasRef}
                  width={460}
                  height={180}
                  onMouseDown={startSign}
                  onMouseMove={drawSign}
                  onMouseUp={stopSign}
                  onMouseLeave={stopSign}
                  onTouchStart={startSign}
                  onTouchMove={drawSign}
                  onTouchEnd={stopSign}
                  className="w-full h-44 cursor-crosshair touch-none"
                />
                {!signatureDone && (
                  <div className="absolute inset-0 flex items-center justify-center pointer-events-none text-slate-500 text-xs font-semibold">
                    ✍️ Signez ici avec votre souris ou votre doigt pour tester
                  </div>
                )}
              </div>

              <div className="mt-4 pt-4 border-t border-slate-800 flex items-center justify-between">
                <div className="text-xs">
                  {signatureDone ? (
                    <span className="text-emerald-400 font-bold flex items-center gap-2 animate-pulse">
                      <CheckCircle2 size={16} /> Devis Scellé • Acompte 30% ({currentTrade.acompte}) Débloqué
                    </span>
                  ) : (
                    <span className="text-slate-400">En attente du paraphe client...</span>
                  )}
                </div>
                <Link
                  href="/register"
                  className="px-4 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl transition shadow-lg shadow-emerald-950"
                >
                  Activer sur mes devis
                </Link>
              </div>
            </div>

          </div>

        </div>
      </section>

      {/* 6. LE CALCULATEUR DE RENTABILITÉ NETTE */}
      <section id="roi" className="py-24 bg-slate-900/40 border-t border-slate-800 relative">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="p-8 sm:p-12 rounded-3xl bg-slate-900 border border-slate-800 shadow-2xl">
            <div className="text-center max-w-2xl mx-auto mb-10">
              <span className="text-xs font-black text-cyan-400 uppercase tracking-widest">
                Télémétrie Financière
              </span>
              <h2 className="text-2xl sm:text-4xl font-black text-white mt-2">
                Combien d'heures et d'argent récupérez-vous en 2027 ?
              </h2>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 items-center">
              
              <div className="space-y-6">
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <label htmlFor="range-quotes-cockpit" className="text-xs font-bold text-slate-300 uppercase">Devis rédigés par semaine :</label>
                    <span className="text-sm font-black text-cyan-400 bg-cyan-950 px-3 py-1 rounded-lg border border-cyan-800 font-mono">
                      {weeklyQuotesCount} devis / semaine
                    </span>
                  </div>
                  <input
                    id="range-quotes-cockpit"
                    type="range"
                    min="1"
                    max="15"
                    value={weeklyQuotesCount}
                    onChange={(e) => setWeeklyQuotesCount(parseInt(e.target.value))}
                    className="w-full h-2.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-cyan-400"
                  />
                </div>

                <div>
                  <div className="flex justify-between items-center mb-2">
                    <label htmlFor="range-rate-cockpit" className="text-xs font-bold text-slate-300 uppercase">Votre taux horaire moyen (HT) :</label>
                    <span className="text-sm font-black text-emerald-400 bg-emerald-950 px-3 py-1 rounded-lg border border-emerald-800 font-mono">
                      {artisanRate} € / heure
                    </span>
                  </div>
                  <input
                    id="range-rate-cockpit"
                    type="range"
                    min="45"
                    max="130"
                    step="5"
                    value={artisanRate}
                    onChange={(e) => setArtisanRate(parseInt(e.target.value))}
                    className="w-full h-2.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-emerald-400"
                  />
                </div>

                <p className="text-xs text-slate-400 italic">
                  * Basé sur une moyenne BTP constatée de 1h30 passée par devis (recherche prix, calculs, relances, facturation).
                </p>
              </div>

              <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-950 to-slate-900 border border-slate-800 flex flex-col justify-between text-center space-y-6">
                <div>
                  <span className="text-[11px] font-black text-slate-400 uppercase tracking-widest">Temps Libre Restitué</span>
                  <div className="text-4xl sm:text-5xl font-black text-cyan-400 mt-2 font-mono">
                    +{monthlyHoursSaved} heures / mois
                  </div>
                  <p className="text-xs text-slate-400 mt-1">
                    Soit <strong className="text-white font-bold">~{Math.round(monthlyHoursSaved / 4)}h de week-end récupérées chaque semaine</strong>
                  </p>
                </div>

                <div className="pt-4 border-t border-slate-800/80">
                  <span className="text-[11px] font-black text-slate-400 uppercase tracking-widest">Valeur de Production Sauvegardée</span>
                  <div className="text-3xl font-black text-white mt-1 font-mono">
                    {monthlyRevenueRecovered.toLocaleString("fr-FR")} € HT / mois
                  </div>
                </div>

                <Link
                  href="/register"
                  className="w-full py-3 bg-cyan-400 hover:bg-cyan-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl transition shadow-lg shadow-cyan-950"
                >
                  Récupérer ce temps maintenant
                </Link>
              </div>

            </div>

          </div>

        </div>
      </section>

      {/* 7. FAQ 2027 */}
      <section id="faq" className="py-24 border-t border-slate-800">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="text-center mb-16">
            <h2 className="text-xs font-black text-cyan-400 uppercase tracking-widest mb-3">
              Questions & Normes 2027
            </h2>
            <p className="text-3xl font-black text-white">
              Questions fréquentes des artisans
            </p>
          </div>

          <div className="space-y-4">
            
            <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
              <h3 className="text-sm font-bold text-white mb-2 flex items-center gap-2">
                <HelpCircle size={18} className="text-cyan-400 shrink-0" />
                <span>Est-ce adapté pour un artisan qui n'aime pas passer du temps sur un écran ?</span>
              </h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Oui. ArtisanFlow AI a été pensé pour le terrain : vous n'avez pas besoin de taper au clavier. Vous appuyez sur le micro de votre téléphone, vous décrivez l'intervention en langage naturel, et l'application s'occupe de toute la mise en page.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
              <h3 className="text-sm font-bold text-white mb-2 flex items-center gap-2">
                <HelpCircle size={18} className="text-cyan-400 shrink-0" />
                <span>Mes devis sont-ils conformes à la réforme fiscale Factur-X 2027 ?</span>
              </h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Absolument. Vos devis et factures intègrent toutes les mentions obligatoires : SIRET, assurance décennale, taux de TVA légaux (5.5%, 10%, 20%), médiateur de la consommation et le format Factur-X requis pour la réforme fiscale.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
              <h3 className="text-sm font-bold text-white mb-2 flex items-center gap-2">
                <HelpCircle size={18} className="text-cyan-400 shrink-0" />
                <span>La signature en ligne est-elle juridiquement valable en France ?</span>
              </h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Oui. La signature électronique horodatée avec preuve d'acceptation et nom du signataire est reconnue conforme au Code Civil et au règlement européen eIDAS.
              </p>
            </div>

          </div>

        </div>
      </section>

      {/* 8. FOOTER FINAL CTA */}
      <section className="py-24 bg-gradient-to-b from-slate-950 to-cyan-950/30 border-t border-slate-800 text-center">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl sm:text-5xl font-black text-white tracking-tight mb-6">
            Passez au standard BTP 2027 dès aujourd'hui.
          </h2>
          <p className="text-slate-300 text-sm max-w-2xl mx-auto mb-8">
            Créez votre espace gratuitement en 30 secondes. Sans carte bancaire, sans engagement.
          </p>
          <Link
            href="/register"
            className="inline-flex items-center gap-3 px-10 py-4.5 bg-gradient-to-r from-cyan-400 to-blue-500 hover:opacity-95 text-slate-950 font-black text-xs uppercase tracking-wider rounded-2xl shadow-2xl shadow-cyan-500/30 hover:scale-105 transition"
          >
            <span>Démarrer Gratuitement</span>
            <ArrowRight size={18} />
          </Link>
        </div>
      </section>

      {/* FOOTER LÉGAL */}
      <footer className="border-t border-slate-800/80 py-8 bg-slate-950 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <span className="font-bold text-slate-300">ArtisanFlow AI</span>
            <span>• L'OS Neural pour Artisans du Bâtiment</span>
          </div>
          <div>
            <span>© {mounted ? new Date().getFullYear() : 2027} ArtisanFlow AI. Édition BTP 2027. Tous droits réservés.</span>
          </div>
        </div>
      </footer>

    </div>
  );
}

