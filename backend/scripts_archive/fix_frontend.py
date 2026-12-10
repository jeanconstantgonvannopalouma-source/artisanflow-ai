import os
import shutil

frontend_base = os.path.join("..", "frontend")
src_app = os.path.join(frontend_base, "src", "app")
root_app = os.path.join(frontend_base, "app")

print("1. Diagnostic des dossiers Frontend...")
has_src_app = os.path.exists(src_app)
has_root_app = os.path.exists(root_app)

print(f" - frontend/src/app existe : {has_src_app}")
print(f" - frontend/app existe     : {has_root_app}")

# Déterminer le vrai dossier de l'application (celui contenant layout.tsx)
if os.path.exists(os.path.join(src_app, "layout.tsx")):
    main_app_dir = src_app
    # Si frontend/app existe en doublon, on supprime le doublon
    if has_root_app:
        print("Suppression du dossier doublon frontend/app pour résoudre le conflit Next.js...")
        shutil.rmtree(root_app, ignore_errors=True)
elif os.path.exists(os.path.join(root_app, "layout.tsx")):
    main_app_dir = root_app
else:
    main_app_dir = src_app if has_src_app else root_app

target_settings_dir = os.path.join(main_app_dir, "settings")
os.makedirs(target_settings_dir, exist_ok=True)
target_file = os.path.join(target_settings_dir, "page.tsx")

page_content = '''"use client";

import React, { useState, useEffect } from "react";
import { Building2, Euro, Save, CheckCircle, Percent, Wrench } from "lucide-react";

export default function SettingsPage() {
  const [settings, setSettings] = useState({
    company_name: "Dupont Chauffage & Rénovation",
    trade: "Plomberie - Chauffage",
    hourly_rate_ht: 65,
    margin_target_pct: 35
  });
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/v1/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88")
      .then((res) => res.json())
      .then((data) => {
        if (data && data.company_name) {
          setSettings({
            company_name: data.company_name || "",
            trade: data.trade || "Plomberie - Chauffage",
            hourly_rate_ht: data.hourly_rate_ht || 65,
            margin_target_pct: data.margin_target_pct || 35
          });
        }
      })
      .catch((err) => console.error("Erreur chargement paramètres:", err))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await fetch("http://127.0.0.1:8000/api/v1/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings)
      });
      if (res.ok) {
        setSaved(true);
        setTimeout(() => setSaved(false), 3000);
      }
    } catch (err) {
      console.error("Erreur sauvegarde:", err);
    }
  };

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 p-6 md:p-10">
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3 text-blue-400">
            <Building2 className="w-8 h-8 text-blue-400" />
            Paramètres & Tarifs de l'Entreprise
          </h1>
          <p className="text-slate-400 mt-1">
            Définissez votre taux horaire et votre marge. L'IA utilisera automatiquement ces tarifs.
          </p>
        </div>

        {saved && (
          <div className="p-4 bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 rounded-xl flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-emerald-400" />
            Vos tarifs ont été enregistrés avec succès !
          </div>
        )}

        <form onSubmit={handleSave} className="bg-slate-800/80 border border-slate-700/80 rounded-2xl p-6 md:p-8 space-y-6 shadow-xl">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                Nom de l'Entreprise
              </label>
              <input
                type="text"
                value={settings.company_name}
                onChange={(e) => setSettings({ ...settings, company_name: e.target.value })}
                className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                Corps de Métier
              </label>
              <input
                type="text"
                value={settings.trade}
                onChange={(e) => setSettings({ ...settings, trade: e.target.value })}
                className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-2 border-t border-slate-700/60">
            <div className="bg-slate-900/60 p-5 rounded-xl border border-slate-700/60 space-y-2">
              <label className="flex items-center gap-2 text-xs font-semibold text-amber-300 uppercase tracking-wider">
                <Euro className="w-4 h-4" />
                Mon Taux Horaire Main d'Œuvre
              </label>
              <div className="relative">
                <input
                  type="number"
                  step="0.5"
                  value={settings.hourly_rate_ht}
                  onChange={(e) => setSettings({ ...settings, hourly_rate_ht: parseFloat(e.target.value) || 0 })}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-2xl font-bold text-amber-300 focus:outline-none focus:border-blue-500"
                />
                <span className="absolute right-4 top-3.5 text-slate-400 font-semibold">€ HT / h</span>
              </div>
              <p className="text-xs text-slate-400">
                Tarif appliqué par l'IA lors des estimations d'heures de pose.
              </p>
            </div>

            <div className="bg-slate-900/60 p-5 rounded-xl border border-slate-700/60 space-y-2">
              <label className="flex items-center gap-2 text-xs font-semibold text-emerald-300 uppercase tracking-wider">
                <Percent className="w-4 h-4" />
                Ma Marge Cible Matériaux
              </label>
              <div className="relative">
                <input
                  type="number"
                  step="1"
                  value={settings.margin_target_pct}
                  onChange={(e) => setSettings({ ...settings, margin_target_pct: parseFloat(e.target.value) || 0 })}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-2xl font-bold text-emerald-300 focus:outline-none focus:border-blue-500"
                />
                <span className="absolute right-4 top-3.5 text-slate-400 font-semibold">%</span>
              </div>
              <p className="text-xs text-slate-400">
                Pourcentage de marge brute calculé sur les fournitures.
              </p>
            </div>
          </div>

          <div className="pt-4 flex justify-end">
            <button
              type="submit"
              className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white font-semibold rounded-xl shadow-lg shadow-blue-500/25 transition-all"
            >
              <Save className="w-5 h-5" />
              Enregistrer mes tarifs
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
'''

with open(target_file, "w", encoding="utf-8") as f:
    f.write(page_content)

print(f"✓ Conflit résolu ! Fichier écrit dans : {target_file}")
