"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabaseClient";
import {
  FileText, Plus, Trash2, Sparkles, Download, CheckCircle2,
  Lock, ArrowRight, Building2, User, MapPin, Calculator, AlertCircle, X
} from "lucide-react";

interface QuoteLine {
  id: string;
  description: string;
  quantity: number;
  unit: string;
  unit_price: number;
  total_ht: number;
}

export default function GuestQuoteGenerator() {
  const router = useRouter();

  // State du devis
  const [clientName, setClientName] = useState("M. Jean DUPONT");
  const [clientEmail, setClientEmail] = useState("jean.dupont@email.fr");
  const [clientAddress, setClientAddress] = useState("14 rue des Lilas, 75011 Paris");
  const [siteAddress, setSiteAddress] = useState("14 rue des Lilas, 75011 Paris");
  const [vatRate, setVatRate] = useState<number>(10); // 20, 10, 5.5, 0 (autoliquidation)
  const [depositPercent, setDepositPercent] = useState<number>(30);

  const [lines, setLines] = useState<QuoteLine[]>([
    {
      id: "1",
      description: "Remplacement tableau électrique secondaire & mise en sécurité NF C 15-100",
      quantity: 1,
      unit: "forfait",
      unit_price: 1250,
      total_ht: 1250,
    },
    {
      id: "2",
      description: "Fourniture et pose de 6 prises étanches IP55 et 2 spots LED encastrés",
      quantity: 1,
      unit: "forfait",
      unit_price: 480,
      total_ht: 480,
    },
    {
      id: "3",
      description: "Main d'œuvre qualifiée & tests de déclenchement différentiel Consuel",
      quantity: 6,
      unit: "heures",
      unit_price: 65,
      total_ht: 390,
    },
  ]);

  // Modale d'inscription / connexion
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authMode, setAuthMode] = useState<"register" | "login">("register");
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  // Calculs financiers automatiques
  const totalHT = lines.reduce((acc, line) => acc + (line.quantity * line.unit_price), 0);
  const totalVAT = (totalHT * vatRate) / 100;
  const totalTTC = totalHT + totalVAT;
  const depositAmount = (totalTTC * depositPercent) / 100;

  // Gestion des lignes
  const updateLine = (id: string, field: keyof QuoteLine, value: any) => {
    setLines((prev) =>
      prev.map((l) => {
        if (l.id === id) {
          const updated = { ...l, [field]: value };
          if (field === "quantity" || field === "unit_price") {
            const q = field === "quantity" ? Number(value) || 0 : l.quantity;
            const p = field === "unit_price" ? Number(value) || 0 : l.unit_price;
            updated.total_ht = q * p;
          }
          return updated;
        }
        return l;
      })
    );
  };

  const addLine = () => {
    const newLine: QuoteLine = {
      id: Date.now().toString(),
      description: "Nouvelle prestation / Fourniture BTP",
      quantity: 1,
      unit: "u",
      unit_price: 150,
      total_ht: 150,
    };
    setLines([...lines, newLine]);
  };

  const removeLine = (id: string) => {
    if (lines.length > 1) {
      setLines(lines.filter((l) => l.id !== id));
    }
  };

  // Déclencheur du bouton principal
  const handleSaveAndGenerate = () => {
    const draftData = {
      clientName,
      clientEmail,
      clientAddress,
      siteAddress,
      vatRate,
      depositPercent,
      totalHT,
      totalVAT,
      totalTTC,
      depositAmount,
      lines,
      createdAt: new Date().toISOString(),
    };

    if (typeof window !== "undefined") {
      localStorage.setItem("artisanflow_guest_draft", JSON.stringify(draftData));
    }

    setShowAuthModal(true);
  };

  // Traitement Auth + Migration Supabase
  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!authEmail || !authPassword) return;

    setAuthLoading(true);
    setAuthError(null);

    try {
      let userSession = null;

      if (authMode === "register") {
        const { data, error } = await supabase.auth.signUp({
          email: authEmail,
          password: authPassword,
          options: {
            data: {
              company_name: companyName || "Mon Entreprise BTP",
            },
          },
        });
        if (error) throw error;
        userSession = data.session;
      } else {
        const { data, error } = await supabase.auth.signInWithPassword({
          email: authEmail,
          password: authPassword,
        });
        if (error) throw error;
        userSession = data.session;
      }

      // Redirection immédiate vers le workspace (le workspace migrera le draft du localStorage)
      router.push("/workspace?action=migrate_draft");
    } catch (err: any) {
      setAuthError(err.message || "Erreur lors de l'authentification.");
    } finally {
      setAuthLoading(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto my-12 bg-slate-900 border border-slate-800 rounded-3xl p-6 sm:p-8 shadow-2xl relative overflow-hidden">
      {/* Background Glow */}
      <div className="absolute top-0 right-0 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />

      {/* Header */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 bg-cyan-500/10 border border-cyan-500/30 rounded-full text-cyan-400 text-xs font-bold mb-3">
            <Sparkles size={14} />
            <span>Essai Direct Sans Inscription</span>
          </div>
          <h2 className="text-2xl sm:text-3xl font-black text-white">
            Créez votre 1er Devis BTP en 30 secondes
          </h2>
          <p className="text-slate-400 text-xs mt-1">
            Personnalisez vos prestations ci-dessous et téléchargez votre devis officiel conforme 2027.
          </p>
        </div>

        <button
          onClick={handleSaveAndGenerate}
          className="inline-flex items-center gap-2 px-6 py-3.5 bg-gradient-to-r from-cyan-400 to-blue-500 hover:opacity-95 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-xl shadow-cyan-500/20 transition shrink-0"
        >
          <Download size={16} />
          <span>Sauvegarder & Télécharger</span>
        </button>
      </div>

      {/* Informations Client */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 my-6 p-4 bg-slate-950/60 rounded-2xl border border-slate-800/80">
        <div>
          <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1 flex items-center gap-1.5">
            <User size={12} className="text-cyan-400" />
            <span>Client</span>
          </label>
          <input
            type="text"
            value={clientName}
            onChange={(e) => setClientName(e.target.value)}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white font-semibold focus:outline-none focus:border-cyan-400"
          />
        </div>

        <div>
          <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">
            Email Client
          </label>
          <input
            type="email"
            value={clientEmail}
            onChange={(e) => setClientEmail(e.target.value)}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white font-semibold focus:outline-none focus:border-cyan-400"
          />
        </div>

        <div>
          <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1 flex items-center gap-1.5">
            <MapPin size={12} className="text-cyan-400" />
            <span>Adresse Facturation</span>
          </label>
          <input
            type="text"
            value={clientAddress}
            onChange={(e) => setClientAddress(e.target.value)}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white font-semibold focus:outline-none focus:border-cyan-400"
          />
        </div>

        <div>
          <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">
            Adresse du Chantier
          </label>
          <input
            type="text"
            value={siteAddress}
            onChange={(e) => setSiteAddress(e.target.value)}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white font-semibold focus:outline-none focus:border-cyan-400"
          />
        </div>
      </div>

      {/* Lignes de devis */}
      <div className="space-y-3">
        <div className="hidden sm:grid grid-cols-12 gap-2 text-[10px] font-bold text-slate-400 uppercase tracking-wider px-2">
          <div className="col-span-6">Désignation des Prestations / Fournitures</div>
          <div className="col-span-2 text-center">Quantité</div>
          <div className="col-span-2 text-right">Prix Unitaire HT</div>
          <div className="col-span-2 text-right">Total HT</div>
        </div>

        {lines.map((line) => (
          <div
            key={line.id}
            className="grid grid-cols-1 sm:grid-cols-12 gap-3 p-3 bg-slate-950/40 border border-slate-800/80 rounded-xl items-center hover:border-slate-700 transition"
          >
            <div className="sm:col-span-6">
              <input
                type="text"
                value={line.description}
                onChange={(e) => updateLine(line.id, "description", e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:border-cyan-400"
              />
            </div>

            <div className="sm:col-span-2 flex items-center gap-1">
              <input
                type="number"
                min="0.1"
                step="0.5"
                value={line.quantity}
                onChange={(e) => updateLine(line.id, "quantity", e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 rounded-lg px-2 py-1.5 text-xs text-center text-white focus:outline-none focus:border-cyan-400"
              />
              <span className="text-[10px] text-slate-400 shrink-0">{line.unit}</span>
            </div>

            <div className="sm:col-span-2 text-right">
              <input
                type="number"
                min="0"
                step="10"
                value={line.unit_price}
                onChange={(e) => updateLine(line.id, "unit_price", e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 rounded-lg px-2 py-1.5 text-xs text-right text-white focus:outline-none focus:border-cyan-400"
              />
            </div>

            <div className="sm:col-span-2 flex items-center justify-end gap-3 text-right">
              <span className="text-xs font-bold text-cyan-400">
                {line.total_ht.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
              </span>
              {lines.length > 1 && (
                <button
                  type="button"
                  onClick={() => removeLine(line.id)}
                  className="text-slate-500 hover:text-rose-400 p-1 transition"
                >
                  <Trash2 size={14} />
                </button>
              )}
            </div>
          </div>
        ))}

        <button
          type="button"
          onClick={addLine}
          className="inline-flex items-center gap-2 px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-semibold transition mt-2"
        >
          <Plus size={14} />
          <span>Ajouter une prestation</span>
        </button>
      </div>

      {/* Récapitulatif Financier & TVA BTP */}
      <div className="mt-8 pt-6 border-t border-slate-800 grid grid-cols-1 md:grid-cols-2 gap-6 items-center">
        {/* Paramètres TVA & Acompte */}
        <div className="space-y-3 bg-slate-950/60 p-4 rounded-2xl border border-slate-800">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-300">Taux de TVA BTP :</span>
            <select
              value={vatRate}
              onChange={(e) => setVatRate(Number(e.target.value))}
              className="bg-slate-900 border border-slate-700 text-xs text-white rounded-lg px-2.5 py-1.5 focus:outline-none focus:border-cyan-400 font-semibold"
            >
              <option value={20}>20% (Standard / Neuf)</option>
              <option value={10}>10% (Rénovation BTP)</option>
              <option value={5.5}>5.5% (Rénovation Énergétique)</option>
              <option value={0}>0% (Autoliquidation Sous-traitance)</option>
            </select>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-300">Acompte demandé :</span>
            <div className="flex items-center gap-2">
              <input
                type="number"
                min="0"
                max="100"
                value={depositPercent}
                onChange={(e) => setDepositPercent(Number(e.target.value))}
                className="w-16 bg-slate-900 border border-slate-700 text-xs text-center text-white rounded-lg px-2 py-1.5 focus:outline-none focus:border-cyan-400 font-semibold"
              />
              <span className="text-xs text-slate-400">%</span>
            </div>
          </div>
        </div>

        {/* Totaux */}
        <div className="space-y-2 text-right">
          <div className="flex justify-between text-xs text-slate-400">
            <span>Total HT :</span>
            <span className="font-semibold text-white">
              {totalHT.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
            </span>
          </div>

          <div className="flex justify-between text-xs text-slate-400">
            <span>TVA ({vatRate}%) :</span>
            <span className="font-semibold text-white">
              {totalVAT.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
            </span>
          </div>

          <div className="flex justify-between text-base font-black text-cyan-400 pt-2 border-t border-slate-800">
            <span>Total TTC :</span>
            <span>{totalTTC.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €</span>
          </div>

          <div className="flex justify-between text-xs font-semibold text-emerald-400">
            <span>Acompte {depositPercent}% à la commande :</span>
            <span>{depositAmount.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €</span>
          </div>
        </div>
      </div>

      {/* MODALE AUTHENTIFICATION */}
      {showAuthModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 sm:p-8 max-w-md w-full shadow-2xl relative">
            <button
              onClick={() => setShowAuthModal(false)}
              className="absolute top-5 right-5 text-slate-400 hover:text-white transition"
            >
              <X size={20} />
            </button>

            <div className="text-center mb-6">
              <div className="inline-flex p-3 bg-cyan-500/10 text-cyan-400 rounded-2xl mb-3 border border-cyan-500/20">
                <FileText size={24} />
              </div>
              <h3 className="text-xl font-black text-white">
                {authMode === "register" ? "Finalisez votre Devis" : "Connexion à votre Espace"}
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                {authMode === "register"
                  ? "Créez votre compte gratuit en 1 clic pour générer le PDF avec vos mentions légales."
                  : "Connectez-vous pour importer directement ce devis."}
              </p>
            </div>

            {authError && (
              <div className="mb-4 p-3 bg-rose-500/10 border border-rose-500/20 rounded-xl flex items-center gap-2 text-rose-400 text-xs font-semibold">
                <AlertCircle size={16} className="shrink-0" />
                <span>{authError}</span>
              </div>
            )}

            <form onSubmit={handleAuthSubmit} className="space-y-3.5">
              {authMode === "register" && (
                <div>
                  <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">
                    Nom de votre Entreprise BTP
                  </label>
                  <div className="relative">
                    <Building2 size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
                    <input
                      type="text"
                      required
                      placeholder="Ex: Élec & Co 75"
                      value={companyName}
                      onChange={(e) => setCompanyName(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl pl-9 pr-3 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-400"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">
                  Votre Adresse Email Pro
                </label>
                <input
                  type="email"
                  required
                  placeholder="artisan@monentreprise.fr"
                  value={authEmail}
                  onChange={(e) => setAuthEmail(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-400"
                />
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">
                  Mot de passe
                </label>
                <input
                  type="password"
                  required
                  minLength={6}
                  placeholder="••••••••••••"
                  value={authPassword}
                  onChange={(e) => setAuthPassword(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-400"
                />
              </div>

              <button
                type="submit"
                disabled={authLoading}
                className="w-full mt-2 py-3 bg-gradient-to-r from-cyan-400 to-blue-500 hover:opacity-95 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-lg shadow-cyan-500/25 transition disabled:opacity-50 flex items-center justify-center gap-2"
              >
                <span>{authLoading ? "Traitement en cours..." : authMode === "register" ? "Générer mon devis & Créer mon compte" : "Se connecter & Importer"}</span>
                <ArrowRight size={16} />
              </button>
            </form>

            <div className="mt-4 pt-4 border-t border-slate-800 text-center text-xs text-slate-400">
              {authMode === "register" ? (
                <span>
                  Déjà un compte ?{" "}
                  <button
                    type="button"
                    onClick={() => { setAuthMode("login"); setAuthError(null); }}
                    className="text-cyan-400 font-bold hover:underline"
                  >
                    Se connecter
                  </button>
                </span>
              ) : (
                <span>
                  Pas encore de compte ?{" "}
                  <button
                    type="button"
                    onClick={() => { setAuthMode("register"); setAuthError(null); }}
                    className="text-cyan-400 font-bold hover:underline"
                  >
                    Créer un compte
                  </button>
                </span>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
