"use client";

import React, { useState, useEffect } from "react";
import { Building2, Save, CheckCircle, AlertCircle, Loader2 } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

export default function SettingsPage() {
  const [settings, setSettings] = useState({
    // Identité de l'entreprise
    company_name: "ArtisanFlow AI",
    legal_name: "",
    legal_form: "SARL",
    siret: "",
    code_nap_ape: "",
    rcs_city: "",
    website: "",

    // Coordonnées & Adresse
    street_address: "",
    postal_code: "",
    city: "",
    phone: "",
    email: "",

    // Assurance Décennale
    insurance_name: "",
    insurance_policy: "",
    insurance_coverage: "",

    // Paramètres fiscaux
    vat_rate_default: "20",
    micro_enterprise: false,

    // Coordonnées bancaires
    iban: "",
    bic: "",
    account_holder: "",

    // Médiateur de la consommation
    mediator_name: "",
    mediator_website: "",

    // Identité visuelle
    logo_url: ""
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  useEffect(() => {
    fetch(`${API_BASE}/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88`)
      .then((res) => {
        if (!res.ok) throw new Error("Erreur de chargement");
        return res.json();
      })
      .then((data) => {
        if (data) {
          setSettings((prev) => ({
            ...prev,
            ...data
          }));
        }
      })
      .catch((err) => console.error("Erreur chargement paramètres:", err))
      .finally(() => setLoading(false));
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value, type } = e.target;
    if (type === "checkbox") {
      const checked = (e.target as HTMLInputElement).checked;
      setSettings((prev) => ({ ...prev, [name]: checked }));
    } else {
      setSettings((prev) => ({ ...prev, [name]: value }));
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    setSaving(true);
    setErrorMessage("");

    try {
      const res = await fetch(`${API_BASE}/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings)
      });

      if (res.ok) {
        setSaved(true);
        setTimeout(() => setSaved(false), 3000);
      } else {
        setErrorMessage("Erreur lors de la sauvegarde sur le serveur.");
      }
    } catch (err) {
      console.error("Erreur sauvegarde:", err);
      setErrorMessage("Impossible de contacter le serveur.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center text-slate-100">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
        <span className="ml-3">Chargement des paramètres...</span>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 p-6 md:p-10">
      <div className="max-w-4xl mx-auto space-y-8">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3 text-blue-400">
            <Building2 className="w-8 h-8 text-blue-400" />
            Paramètres de l'Artisan
          </h1>
          <p className="text-slate-400 mt-1">
            Informations légales, fiscales et coordonnées requises pour la facturation et les devis.
          </p>
        </div>

        {saved && (
          <div className="flex items-center gap-2 p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-400 text-sm">
            <CheckCircle className="w-5 h-5 shrink-0" />
            <span>Paramètres enregistrés avec succès !</span>
          </div>
        )}

        {errorMessage && (
          <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        <form onSubmit={handleSave} className="space-y-8">
          {/* Section: Identité de l'entreprise */}
          <div className="bg-slate-800/40 border border-slate-800 p-6 rounded-2xl space-y-4">
            <h2 className="text-lg font-semibold text-slate-200 border-b border-slate-700/60 pb-2">
              Identité de l'entreprise
            </h2>
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Raison sociale
                </label>
                <input
                  type="text"
                  name="company_name"
                  value={settings.company_name}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="ArtisanFlow SAS"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Forme juridique
                </label>
                <select
                  name="legal_form"
                  value={settings.legal_form}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                >
                  <option value="SARL">SARL</option>
                  <option value="SASU">SASU</option>
                  <option value="SAS">SAS</option>
                  <option value="EURL">EURL</option>
                  <option value="EI">Entreprise Individuelle (EI)</option>
                  <option value="Micro-entreprise">Micro-entreprise</option>
                  <option value="Autre">Autre</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Numéro SIRET (14 chiffres)
                </label>
                <input
                  type="text"
                  name="siret"
                  maxLength={14}
                  value={settings.siret}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="12345678900018"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Code NAF / APE
                </label>
                <input
                  type="text"
                  name="code_nap_ape"
                  value={settings.code_nap_ape}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="4322A"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Ville du RCS
                </label>
                <input
                  type="text"
                  name="rcs_city"
                  value={settings.rcs_city}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="Paris"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Site internet
                </label>
                <input
                  type="text"
                  name="website"
                  value={settings.website}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="https://artisanflow.fr"
                />
              </div>
            </div>
          </div>

          {/* Section: Coordonnées & Adresse */}
          <div className="bg-slate-800/40 border border-slate-800 p-6 rounded-2xl space-y-4">
            <h2 className="text-lg font-semibold text-slate-200 border-b border-slate-700/60 pb-2">
              Adresse et Coordonnées
            </h2>
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Adresse (Rue)
                </label>
                <input
                  type="text"
                  name="street_address"
                  value={settings.street_address}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="12 rue des Artisans"
                />
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                    Code postal
                  </label>
                  <input
                    type="text"
                    name="postal_code"
                    value={settings.postal_code}
                    onChange={handleChange}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                    placeholder="75001"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                    Ville
                  </label>
                  <input
                    type="text"
                    name="city"
                    value={settings.city}
                    onChange={handleChange}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                    placeholder="Paris"
                  />
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                    Téléphone
                  </label>
                  <input
                    type="text"
                    name="phone"
                    value={settings.phone}
                    onChange={handleChange}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                    placeholder="+33 1 42 68 00 00"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                    Email professionnel
                  </label>
                  <input
                    type="email"
                    name="email"
                    value={settings.email}
                    onChange={handleChange}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                    placeholder="contact@artisanflow.fr"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Section: Fiscalité */}
          <div className="bg-slate-800/40 border border-slate-800 p-6 rounded-2xl space-y-4">
            <h2 className="text-lg font-semibold text-slate-200 border-b border-slate-700/60 pb-2">
              Paramètres fiscaux & TVA
            </h2>
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Taux de TVA par défaut
                </label>
                <select
                  name="vat_rate_default"
                  value={settings.vat_rate_default}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                >
                  <option value="20">20 % (Standard)</option>
                  <option value="10">10 % (Rénovation)</option>
                  <option value="5.5">5,5 % (Rénovation énergétique)</option>
                  <option value="0">0 % (Autoliquidation)</option>
                </select>
              </div>

              <div className="flex items-center mt-6">
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    name="micro_enterprise"
                    checked={settings.micro_enterprise}
                    onChange={handleChange}
                    className="w-5 h-5 rounded bg-slate-900 border border-slate-700 text-blue-600 focus:ring-0"
                  />
                  <span className="text-sm text-slate-300">
                    Micro-entreprise (TVA non applicable - art. 293 B du CGI)
                  </span>
                </label>
              </div>
            </div>
          </div>

          {/* Section: Assurance Décennale */}
          <div className="bg-slate-800/40 border border-slate-800 p-6 rounded-2xl space-y-4">
            <h2 className="text-lg font-semibold text-slate-200 border-b border-slate-700/60 pb-2">
              Assurance Décennale
            </h2>
            <div className="grid md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Compagnie d'assurance
                </label>
                <input
                  type="text"
                  name="insurance_name"
                  value={settings.insurance_name}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="AXA Assurances Pro"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Numéro de contrat
                </label>
                <input
                  type="text"
                  name="insurance_policy"
                  value={settings.insurance_policy}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="POL-2025-001"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Couverture géographique
                </label>
                <input
                  type="text"
                  name="insurance_coverage"
                  value={settings.insurance_coverage}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="France métropolitaine"
                />
              </div>
            </div>
          </div>

          {/* Section: Coordonnées bancaires */}
          <div className="bg-slate-800/40 border border-slate-800 p-6 rounded-2xl space-y-4">
            <h2 className="text-lg font-semibold text-slate-200 border-b border-slate-700/60 pb-2">
              Coordonnées bancaires
            </h2>
            <div className="grid md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Titulaire du compte
                </label>
                <input
                  type="text"
                  name="account_holder"
                  value={settings.account_holder}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="ArtisanFlow SAS"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  IBAN
                </label>
                <input
                  type="text"
                  name="iban"
                  value={settings.iban}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="FR76 1820 6002 0001 2345 6789 012"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  BIC / SWIFT
                </label>
                <input
                  type="text"
                  name="bic"
                  value={settings.bic}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="AGRIFRPP"
                />
              </div>
            </div>
          </div>

          {/* Section: Médiateur */}
          <div className="bg-slate-800/40 border border-slate-800 p-6 rounded-2xl space-y-4">
            <h2 className="text-lg font-semibold text-slate-200 border-b border-slate-700/60 pb-2">
              Médiateur de la consommation
            </h2>
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Nom du médiateur
                </label>
                <input
                  type="text"
                  name="mediator_name"
                  value={settings.mediator_name}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="CNCC Médiation"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                  Site web du médiateur
                </label>
                <input
                  type="text"
                  name="mediator_website"
                  value={settings.mediator_website}
                  onChange={handleChange}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus:border-blue-500"
                  placeholder="https://www.mediateur-artisanat.fr"
                />
              </div>
            </div>
          </div>

          {/* Bouton de sauvegarde */}
          <div className="flex justify-end pt-4">
            <button
              type="submit"
              disabled={saving}
              className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-semibold rounded-xl shadow-lg shadow-blue-500/25 transition-all"
            >
              {saving ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Enregistrement en cours...
                </>
              ) : (
                <>
                  <Save className="w-5 h-5" />
                  Enregistrer les paramètres
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}