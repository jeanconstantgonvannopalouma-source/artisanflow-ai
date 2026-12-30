"use client";

import React, { useState, useEffect } from "react";
import { Building2, Euro, Save, CheckCircle, Percent, Wrench, Lock, MapPin, Mail, Globe, CreditCard, Shield, Mic, Calendar, Loader2, X } from "lucide-react";

export default function SettingsPage() {
  const [settings, setSettings] = useState({
    // Identité
    company_name: "ArtisanFlow AI",
    trade: "Plomberie - Chauffage - Électricité",
    siret: "",
    siret_valid: false,
    siret_pattern: /^\d{14}$/,
    siret_error: "",
    code_nap_ape: "",
    code_nap_ape_error: "",
    rcs_city: "",
    rcs_city_error: "",
    website: "",
    // Assurance Décennale
    insurance_name: "",
    insurance_policy: "",
    insurance_coverage: "",
    // Paramètres fiscaux
    vat_rate_default: "20",
    vat_rate_options: ["20", "10", "5.5", "0"],
    vat_default_error: "",
    micro_enterprise: false,
    micro_enterprise_error: "",
    // Coordonnées bancaires
    iban: "",
    iban_error: "",
    bic: "",
    bic_error: "",
    account_holder: "",
    // Médiateur de la consommation
    mediator_name: "",
    mediator_website: "",
    // Identité visuelle
    logo_url: "",
    // Identité de l'entreprise
    legal_name: "",
    legal_form: "SARL",
    // Adresse
    street_address: "",
    postal_code: "",
    city: "",
    // Métadonnées
    tenant_id: "1f6bab05-2753-49da-a452-1c4ee6ea9a88",
    loading: true,
    saved: false,
    saving: false,
    error: ""
};

const [saved, setSaved] = useState(false);

useEffect(() => {
  fetch("${API_BASE}/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88")
    .then((res) => res.json())
    .then((data) => {
      if (data) {
        setSettings({
          company_name: data.company_name || "",
          trade: data.trade || "Plomberie - Chauffage - Électricité",
          siret: data.siret || "",
          code_nap_ape: data.code_nap_ape || "",
          rcs_city: data.rcs_city || "",
          website: data.website || "",
          insurance_name: data.insurance_name || "",
          insurance_policy: data.insurance_policy || "",
          insurance_coverage: data.insurance_coverage || "",
          vat_rate_default: data.vat_rate_default || "20",
          micro_enterprise: data.micro_enterprise || false,
          mediator_name: data.mediator_name || "",
          mediator_website: data.mediator_website || "",
          logo_url: data.logo_url || "",
          phone: data.phone || "",
          email: data.email || "",
          legal_name: data.company_name || "",
          legal_form: "SARL",
          street_address: "",
          postal_code: "",
          city: ""
        });
      }
    })
    .catch((err) => console.error("Erreur chargement paramètres:", err))
    .finally(() => setLoading(false));
};

const handleInputChange = (e: React.ChangeEvent) => {
  const { value, name } = e.target;
  setSettings(s => {
    if (name.includes("siret")) {
      const valid = e.target.value.length === 14 && /^\d{14}$/.test(e.target.value);
      return { ...s, siret: e.target.value, siret_valid: valid, siret_error: valid ? "" : "14 chiffres requis" };
    }
    if (name.includes("micro_enterprise")) {
      return { ...s, micro_enterprise: e.target.checked, micro_enterprise_error: "" };
    }
    return { ...s, [e.target.name]: e.target.value, [e.target.name + "_error"]: "" };
  };
};

const handleSave = async (e: React.FormEvent) => {
  e.preventDefault();
  setSaved(false);
  setSaving(true);

  let valid = true;
  if (settings.siret && !settings.siret_valid) {
    valid = false;
  }
  if (settings.micro_enterprise && !settings.micro_enterprise_error) {
    // Validation micro-entreprise ok
  }

  try {
    const res = await fetch("${API_BASE}/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings)
    });
    if (res.ok) {
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } else {
      setSettings(s => ({ ...s, error: "Erreur lors de la sauvegarde" }));
    }
  } catch (err) {
    console.error("Erreur sauvegarde:", err);
  }
  setSaving(false);
};

return (
  <div className="min-h-screen bg-slate-900 text-slate-100 p-6 md:p-10">
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-3xl font-bold flex items-center gap-3 text-blue-400">
          <Building2 className="w-8 h-8 text-blue-400" />
          Paramètres de l'Artisan
        </h1>
        <p className="text-slate-400 mt-1">
          Informations légales et fiscales requises par la réglementation BTP.
        </p>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        {/* Identité de l'entreprise */}
        <div className="space-y-6">
          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
              Raison sociale
            </label>
            <input
              type="text"
              value={settings.company_name}
              onChange={(e) => setSettings(s => ({ ...s, company_name: e.target.value }))}
              className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
              placeholder="ArtisanFlow SAS"
            />
            {settings.company_name_error && (
              <p className="text-xs text-red-400 mt-2">{settings.company_name_error}</p>
            </div>
            {/div}
            {/div}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
              Forme juridique
            </label>
            <select
              value={settings.legal_form}
              onChange={(e) => setSettings(s => ({ ...s, legal_form: e.target.value }))>
              <option value="SARL">SARL</option>
              <option value="SASU">SASU</option>
              <option value="EURL">EURL</option>
              <option value="Micro-entreprise">Micro-entreprise</option>
              <option value="Autre">Autre</option>
            </select>
            {settings.legal_form_error && (
              <p className="text-xs text-red-400 mt-2">{settings.legal_form_error}</p>
            </div>
            {/div}
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, siret: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="123 458 712 00018"
            }
            {/div>
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, code_nap_ape: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="4710B"
            }
            {/div>
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, rcs_city: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="Paris"
            }
            {/div>
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, website: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="https://artisanflow.fr"
            }
            {/div>
            {/div}
          </div>

        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
            Compagnie d'assurance
            </label>
            <input
              type="text"
              onChange={(e) => setSettings(s => ({ ...s, insurance_name: e.target.value }))
              className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
              placeholder="AXA Assurances Pro"
            />
            {settings.insurance_name_error && (
              <p className="text-xs text-red-400 mt-2">{settings.insurance_name_error}</p>
            </div>
            {/div}
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, insurance_policy: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="POL-2025-001"
            }
            {/div>
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, insurance_coverage: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="France métropolitaine"
            }
            {/div>
            {/div}
          </div>

        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
            Taux de TVA par défaut
            </label>
            <select
              onChange={(e) => setSettings(s => ({ ...s, vat_rate_default: e.target.value }))
              className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
              >
              <option value="20">20 % (Standard)</option>
              <option value="10">10 % (Rénovation)</option>
              <option value="5.5">5,5 % (Rénovation énergétique)</option>
              <option value="0">0 % (Autoliquidation sous-traitance)</option>
            </select>
            {settings.vat_rate_default_error && (
              <p className="text-xs text-red-400 mt-2">{settings.vat_rate_default_error}</p>
            </div>
            {/div}
            {/div}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
              Micro-entreprise (art. 293 B CGI)
            </div>
            <div className="flex items-center">
              <input
                type="checkbox"
                checked={settings.micro_enterprise}
                onChange={(e) => setSettings(s => ({ ...s, micro_enterprise: e.target.checked }))}
                className="w-5 h-5 bg-slate-800 border border-slate-700 rounded-xl border-solid p-1"
              />
              <span className="ml-2 text-sm text-slate-300">
                Artisan micro-entreprise (tva non applicable art. 293 B CGI)
              </div>
            </div>
            {settings.micro_enterprise_error && (
              <p className="text-xs text-red-400 mt-2">{settings.micro_enterprise_error}</p>
            </div>
            {/div}
            {/div}
          </div>

        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
            IBAN
            </label>
            <input
              type="text"
              onChange={(e) => setSettings(s => {
                const v = e.target.value.replace(/[^0-9A-Z]/g, "").toUpperCase();
                const valid = v.length >= 10;
                return { ...s, iban: v, iban_error: valid ? "" : "IBAN invalide" };
              }
              className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
              placeholder="FR76 1820 6002 0001 2345 6789 012"
            }
            {/div>
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, bic: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="AGRIFRPP"
            }
            {/div>
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, account_holder: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="ArtisanFlow SAS"
            }
            {/div>
            {/div}
          </div>

        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
            Nom du médiateur
            </label>
            <input
              type="text"
              onChange={(e) => setSettings(s => ({ ...s, mediator_name: e.target.value }))
              className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
              placeholder="CNCC Artisanat"
            />
            {settings.mediator_name_error && (
              <p className="text-xs text-red-400 mt-2">{settings.mediator_name_error}</p>
            </div>
            {/div>
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, mediator_website: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="https://www.médiateur-artinartisan.fr"
            }
            {/div>
            {/div}
          </div>

        <div>
          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, company_name: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="ArtisanFlow SAS"
            }
            {/div>
            {/div}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
              Adresse complète
            </label>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                onChange={(e) => setSettings(s => ({ ...s, street_address: e.target.value }))
                className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
                placeholder="Rue"
              />
              <input
                type="text"
                onChange={(e) => setSettings(s => ({ ...s, postal_code: e.target.value }))
                className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
                placeholder="Code postal"
              />
              <input
                type="text"
                onChange={(e) => setSettings(s => ({ ...s, city: e.target.value }))
                className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
                placeholder="Ville"
              />
            </div>
            {/div}
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, phone: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="+33 1 42 68 00 00"
            }
            {/div>
            {/div}
          </div>

          <input
            type="email"
            onChange={(e) => setSettings(s => ({ ...s, email: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="contact@artisanflow.fr"
            }
            {/div>
            {/div}
          </div>

          <input
            type="text"
            onChange={(e) => setSettings(s => ({ ...s, logo_url: e.target.value }))
            className="w-full bg-slate-900/90 border border-slate-700 rounded-xl px-4 py-3 text-slate-100 focus:outline-none focus-border-blue-500"
            placeholder="https://artisanflow.fr/logo.png"
            }
            {/div>
            {/div}
          </div>

        <div className="mt-6 flex justify-end">
          <button
            type="submit"
            className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white font-semibold rounded-lg shadow-lg shadow-blue-500/25 transition-all"
            onClick={(e) => handleSave(e)}
            >
            <Save className="w-5 h-5" />
            Enregistrer les paramètres
          </button>
        </div>
      </div>
    </div>
  );