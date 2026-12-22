"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";

import {
  Building2,
  Euro,
  ShieldCheck,
  Landmark,
  Save,
  CheckCircle2,
  X,
  AlertCircle,
  Percent,
} from "lucide-react";

import { API_BASE } from "@/services/api";

// ======================================================
// TYPES
// ======================================================

interface CompanySettings {
  company_name: string;
  trade: string;

  hourly_rate_ht: number;
  margin_target_pct: number;
  default_vat_rate: number;

  address: string;
  phone: string;
  email: string;

  siren: string;
  siret: string;
  rcs_city: string;
  vat_number: string;

  decennial_insurance_name: string;
  decennial_policy: string;
  decennial_coverage_area: string;

  bank_name: string;
  iban: string;
  bic: string;

  google_review_url: string;
}

interface CompanySettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

type SettingsTab = "general" | "pricing" | "legal";

// ======================================================
// CONFIGURATION
// ======================================================

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

const DEFAULT_SETTINGS: CompanySettings = {
  company_name: "",
  trade: "Plomberie - Chauffage",

  hourly_rate_ht: 65,
  margin_target_pct: 35,
  default_vat_rate: 10,

  address: "",
  phone: "",
  email: "",

  siren: "",
  siret: "",
  rcs_city: "",
  vat_number: "",

  decennial_insurance_name: "",
  decennial_policy: "",
  decennial_coverage_area: "France Métropolitaine",

  bank_name: "",
  iban: "",
  bic: "",

  google_review_url: "",
};

// ======================================================
// STYLES
// ======================================================

const inputClass = `
  w-full
  min-w-0
  px-3
  py-2.5
  rounded-xl
  border
  border-slate-300
  bg-white
  text-slate-900
  text-sm
  font-medium
  opacity-100
  cursor-text
  transition-colors
  focus:outline-none
  focus:ring-2
  focus:ring-blue-500
  focus:border-blue-500
  disabled:bg-slate-100
  disabled:cursor-not-allowed
`;

const labelClass =
  "block text-xs font-bold text-slate-700 uppercase mb-1.5";

// ======================================================
// UTILITAIRES
// ======================================================

function toNumber(value: unknown, fallback: number): number {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }

  const parsed = Number(value);

  return Number.isFinite(parsed) ? parsed : fallback;
}

function normalizeSettings(
  data: Partial<CompanySettings>
): CompanySettings {
  return {
    ...DEFAULT_SETTINGS,
    ...data,

    company_name: data.company_name ?? "",
    trade: data.trade ?? DEFAULT_SETTINGS.trade,

    hourly_rate_ht: toNumber(
      data.hourly_rate_ht,
      DEFAULT_SETTINGS.hourly_rate_ht
    ),

    margin_target_pct: toNumber(
      data.margin_target_pct,
      DEFAULT_SETTINGS.margin_target_pct
    ),

    default_vat_rate: toNumber(
      data.default_vat_rate,
      DEFAULT_SETTINGS.default_vat_rate
    ),

    address: data.address ?? "",
    phone: data.phone ?? "",
    email: data.email ?? "",

    siren: data.siren ?? "",
    siret: data.siret ?? "",
    rcs_city: data.rcs_city ?? "",
    vat_number: data.vat_number ?? "",

    decennial_insurance_name:
      data.decennial_insurance_name ?? "",

    decennial_policy:
      data.decennial_policy ?? "",

    decennial_coverage_area:
      data.decennial_coverage_area ??
      DEFAULT_SETTINGS.decennial_coverage_area,

    bank_name: data.bank_name ?? "",
    iban: data.iban ?? "",
    bic: data.bic ?? "",

    google_review_url: data.google_review_url ?? "",
  };
}

// ======================================================
// MODAL
// ======================================================

export default function CompanySettingsModal({
  isOpen,
  onClose,
}: CompanySettingsModalProps) {

  const [activeTab, setActiveTab] =
    useState<SettingsTab>("pricing");

  const [settings, setSettings] =
    useState<CompanySettings>(DEFAULT_SETTINGS);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [savedSuccess, setSavedSuccess] = useState(false);

  const [error, setError] = useState<string | null>(null);

  // ====================================================
  // CHARGEMENT DES PARAMETRES
  // ====================================================

  useEffect(() => {
    if (!isOpen) return;

    let cancelled = false;

    const loadSettings = async () => {
      setLoading(true);
      setError(null);
      setSavedSuccess(false);

      try {
        const response = await axios.get(
          `${API_BASE}/settings/?tenant_id=${TENANT_ID}`
        );

        if (cancelled) return;

        if (!response.data) {
          throw new Error("Réponse API vide");
        }

        setSettings(normalizeSettings(response.data));

      } catch (err) {
        if (cancelled) return;

        console.error(
          "Erreur chargement paramètres :",
          err
        );

        setError(
          "Impossible de charger les paramètres de l'entreprise."
        );

      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    loadSettings();

    return () => {
      cancelled = true;
    };

  }, [isOpen]);

  // ====================================================
  // MODIFICATION DES CHAMPS
  // ====================================================

  const updateField = <K extends keyof CompanySettings>(
    field: K,
    value: CompanySettings[K]
  ) => {
    setSettings((previous) => ({
      ...previous,
      [field]: value,
    }));

    setSavedSuccess(false);
    setError(null);
  };

  // ====================================================
  // ENREGISTREMENT
  // ====================================================

  const handleSave = async (
    event: React.FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault();

    if (saving || loading || error) return;

    if (!settings.company_name.trim()) {
      setError("Le nom de l'entreprise est obligatoire.");
      setActiveTab("general");
      return;
    }

    setSaving(true);
    setSavedSuccess(false);
    setError(null);

    try {
      await axios.put(
        `${API_BASE}/settings/?tenant_id=${TENANT_ID}`,
        settings
      );

      setSavedSuccess(true);

      window.dispatchEvent(
        new Event("refreshDashboard")
      );

      window.setTimeout(() => {
        onClose();
      }, 1200);

    } catch (err) {
      console.error(
        "Erreur sauvegarde paramètres :",
        err
      );

      setError(
        axios.isAxiosError(err)
          ? `Erreur lors de l'enregistrement : ${
              err.response?.data?.detail
                ? typeof err.response.data.detail === "string"
                  ? err.response.data.detail
                  : "données refusées par le serveur"
                : err.message
            }`
          : "Une erreur inconnue est survenue."
      );

    } finally {
      setSaving(false);
    }
  };

  // ====================================================
  // AFFICHAGE
  // ====================================================

  if (!isOpen) return null;

  return (
    <div
      className="
        fixed inset-0 z-50
        flex items-center justify-center
        bg-slate-900/60
        backdrop-blur-xs
        p-4
        overflow-y-auto
      "
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="company-settings-title"
        className="
          bg-white
          rounded-3xl
          shadow-2xl
          max-w-2xl
          w-full
          overflow-hidden
          border border-slate-100
          my-8
        "
      >

        {/* ============================================ */}
        {/* HEADER */}
        {/* ============================================ */}

        <div className="p-6 bg-slate-900 text-white flex justify-between items-center">

          <div className="flex items-center gap-3">

            <div className="p-2.5 bg-blue-600 rounded-xl">
              <Building2 size={22} />
            </div>

            <div>
              <h3
                id="company-settings-title"
                className="font-bold text-lg"
              >
                Paramètres & Tarifs de l'Entreprise
              </h3>

              <p className="text-xs text-slate-400">
                Mentions légales BTP obligatoires appliquées
                sur devis, factures et relances.
              </p>
            </div>

          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Fermer les paramètres"
            className="p-2 text-slate-400 hover:text-white rounded-xl"
          >
            <X size={20} />
          </button>

        </div>

        {/* ============================================ */}
        {/* NAVIGATION */}
        {/* ============================================ */}

        <div className="flex border-b border-slate-100 bg-slate-50/70 px-6 pt-3 text-xs font-bold gap-4 overflow-x-auto">

          <button
            type="button"
            onClick={() => setActiveTab("pricing")}
            className={`pb-3 px-2 border-b-2 flex items-center gap-2 whitespace-nowrap ${
              activeTab === "pricing"
                ? "border-blue-600 text-blue-600"
                : "border-transparent text-slate-500"
            }`}
          >
            <Euro size={15} />
            Tarifs & Marges BTP
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("general")}
            className={`pb-3 px-2 border-b-2 flex items-center gap-2 whitespace-nowrap ${
              activeTab === "general"
                ? "border-blue-600 text-blue-600"
                : "border-transparent text-slate-500"
            }`}
          >
            <Building2 size={15} />
            Identité & Coordonnées
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("legal")}
            className={`pb-3 px-2 border-b-2 flex items-center gap-2 whitespace-nowrap ${
              activeTab === "legal"
                ? "border-blue-600 text-blue-600"
                : "border-transparent text-slate-500"
            }`}
          >
            <ShieldCheck size={15} />
            Décennale & Banque
          </button>

        </div>

        {/* ============================================ */}
        {/* FORMULAIRE */}
        {/* ============================================ */}

        <form
          onSubmit={handleSave}
          className="p-6 space-y-4"
        >

          {/* CHARGEMENT */}

          {loading && (
            <div
              role="status"
              className="text-center py-10 text-slate-500 text-sm"
            >
              Chargement des paramètres...
            </div>
          )}

          {/* ERREUR */}

          {error && (
            <div
              role="alert"
              className="p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-xs flex gap-2"
            >
              <AlertCircle size={18} className="shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* SUCCES */}

          {savedSuccess && (
            <div
              role="status"
              className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-emerald-700 text-xs font-bold flex items-center gap-2"
            >
              <CheckCircle2 size={18} />

              Paramètres enregistrés avec succès !
            </div>
          )}

          {!loading && (

            <>

              {/* ==================================== */}
              {/* ONGLET 1 : TARIFS */}
              {/* ==================================== */}

              {activeTab === "pricing" && (

                <div className="space-y-4">

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">

                    {/* TARIF HORAIRE */}

                    <div className="bg-amber-50/50 p-4 rounded-2xl border border-amber-200/60 space-y-2">

                      <label
                        htmlFor="hourly-rate"
                        className="flex items-center gap-2 text-xs font-bold text-amber-900 uppercase"
                      >
                        <Euro size={14} />
                        Taux Horaire Main d'Œuvre
                      </label>

                      <div className="relative">

                        <input
                          id="hourly-rate"
                          type="number"
                          step="0.5"
                          min="0"
                          required
                          value={settings.hourly_rate_ht}
                          onChange={(e) =>
                            updateField(
                              "hourly_rate_ht",
                              Number(e.target.value)
                            )
                          }
                          className={`${inputClass} pr-24 text-xl font-black text-amber-950`}
                        />

                        <span className="absolute right-3 top-3 text-xs font-bold text-slate-400 pointer-events-none">
                          € HT / heure
                        </span>

                      </div>

                      <p className="text-[11px] text-slate-500">
                        Tarif appliqué automatiquement par l'IA
                        lors de la dictée vocale des chantiers.
                      </p>

                    </div>

                    {/* MARGE */}

                    <div className="bg-emerald-50/50 p-4 rounded-2xl border border-emerald-200/60 space-y-2">

                      <label
                        htmlFor="margin-target"
                        className="flex items-center gap-2 text-xs font-bold text-emerald-900 uppercase"
                      >
                        <Percent size={14} />
                        Marge Cible Matériaux
                      </label>

                      <div className="relative">

                        <input
                          id="margin-target"
                          type="number"
                          step="1"
                          min="0"
                          required
                          value={settings.margin_target_pct}
                          onChange={(e) =>
                            updateField(
                              "margin_target_pct",
                              Number(e.target.value)
                            )
                          }
                          className={`${inputClass} pr-24 text-xl font-black text-emerald-950`}
                        />

                        <span className="absolute right-3 top-3 text-xs font-bold text-slate-400 pointer-events-none">
                          % de marge
                        </span>

                      </div>

                      <p className="text-[11px] text-slate-500">
                        Marge brute calculée pour vous alerter
                        sur la rentabilité des chantiers.
                      </p>

                    </div>

                  </div>

                  {/* TVA */}

                  <div>

                    <label
                      htmlFor="default-vat-rate"
                      className={labelClass}
                    >
                      Taux de TVA par défaut (Rénovation BTP)
                    </label>

                    <select
                      id="default-vat-rate"
                      value={settings.default_vat_rate}
                      onChange={(e) =>
                        updateField(
                          "default_vat_rate",
                          Number(e.target.value)
                        )
                      }
                      className={inputClass}
                    >

                      <option value={10}>
                        10 % - Taux réduit rénovation
                      </option>

                      <option value={5.5}>
                        5,5 % - Transition énergétique
                      </option>

                      <option value={20}>
                        20 % - Taux normal
                      </option>

                    </select>

                  </div>

                  {/* AVIS GOOGLE */}

                  <div>

                    <label
                      htmlFor="google-review-url"
                      className={labelClass}
                    >
                      Lien Collecte Avis Google 5★
                    </label>

                    <input
                      id="google-review-url"
                      type="text"
                      placeholder="https://g.page/r/..."
                      value={settings.google_review_url}
                      onChange={(e) =>
                        updateField(
                          "google_review_url",
                          e.target.value
                        )
                      }
                      className={inputClass}
                    />

                  </div>

                </div>

              )}

              {/* ==================================== */}
              {/* ONGLET 2 : IDENTITE */}
              {/* ==================================== */}

              {activeTab === "general" && (

                <div className="space-y-4">

                  {/* NOM ET METIER */}

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">

                    <div>

                      <label
                        htmlFor="company-name"
                        className={labelClass}
                      >
                        Raison Sociale / Nom Entreprise *
                      </label>

                      <input
                        id="company-name"
                        type="text"
                        required
                        autoComplete="organization"
                        value={settings.company_name}
                        onChange={(e) =>
                          updateField(
                            "company_name",
                            e.target.value
                          )
                        }
                        className={inputClass}
                      />

                    </div>

                    <div>

                      <label
                        htmlFor="company-trade"
                        className={labelClass}
                      >
                        Corps de Métier / Spécialité
                      </label>

                      <input
                        id="company-trade"
                        type="text"
                        value={settings.trade}
                        onChange={(e) =>
                          updateField(
                            "trade",
                            e.target.value
                          )
                        }
                        className={inputClass}
                      />

                    </div>

                  </div>

                  {/* ================================= */}
                  {/* SIRET ET TVA */}
                  {/* ================================= */}

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">

                    <div>

                      <label
                        htmlFor="company-siret"
                        className={labelClass}
                      >
                        Numéro SIRET
                      </label>

                      <input
                        id="company-siret"
                        name="siret"
                        type="text"
                        inputMode="numeric"
                        maxLength={14}
                        autoComplete="off"
                        value={settings.siret}
                        onChange={(e) =>
                          updateField(
                            "siret",
                            e.target.value.replace(/\D/g, "")
                          )
                        }
                        className={`${inputClass} font-mono`}
                      />

                    </div>

                    <div>

                      <label
                        htmlFor="company-vat"
                        className={labelClass}
                      >
                        N° TVA Intracommunautaire
                      </label>

                      <input
                        id="company-vat"
                        name="vat_number"
                        type="text"
                        autoComplete="off"
                        value={settings.vat_number}
                        onChange={(e) =>
                          updateField(
                            "vat_number",
                            e.target.value
                          )
                        }
                        className={`${inputClass} font-mono`}
                      />

                    </div>

                  </div>

                  {/* ================================= */}
                  {/* ADRESSE */}
                  {/* ================================= */}

                  <div>

                    <label
                      htmlFor="company-address"
                      className={labelClass}
                    >
                      Adresse Siège Social
                    </label>

                    <input
                      id="company-address"
                      name="address"
                      type="text"
                      autoComplete="street-address"
                      value={settings.address}
                      onChange={(e) =>
                        updateField(
                          "address",
                          e.target.value
                        )
                      }
                      className={inputClass}
                    />

                  </div>

                  {/* ================================= */}
                  {/* TELEPHONE ET EMAIL */}
                  {/* ================================= */}

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">

                    <div>

                      <label
                        htmlFor="company-phone"
                        className={labelClass}
                      >
                        Téléphone Professionnel
                      </label>

                      <input
                        id="company-phone"
                        name="phone"
                        type="tel"
                        autoComplete="tel"
                        value={settings.phone}
                        onChange={(e) =>
                          updateField(
                            "phone",
                            e.target.value
                          )
                        }
                        className={inputClass}
                      />

                    </div>

                    <div>

                      <label
                        htmlFor="company-email"
                        className={labelClass}
                      >
                        Email de Contact
                      </label>

                      <input
                        id="company-email"
                        name="email"
                        type="email"
                        autoComplete="email"
                        value={settings.email}
                        onChange={(e) =>
                          updateField(
                            "email",
                            e.target.value
                          )
                        }
                        className={inputClass}
                      />

                    </div>

                  </div>

                </div>

              )}

              {/* ==================================== */}
              {/* ONGLET 3 : DECENNALE ET BANQUE */}
              {/* ==================================== */}

              {activeTab === "legal" && (

                <div className="space-y-4">

                  {/* ASSURANCE */}

                  <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200/70 space-y-3">

                    <div className="flex items-center gap-2 text-xs font-bold text-slate-800 uppercase">
                      <ShieldCheck
                        size={16}
                        className="text-blue-600"
                      />

                      Assurance Garantie Décennale
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">

                      <div>

                        <label
                          htmlFor="insurance-name"
                          className={labelClass}
                        >
                          Compagnie d'Assurance
                        </label>

                        <input
                          id="insurance-name"
                          type="text"
                          placeholder="Ex : AXA Assurances Pro"
                          value={settings.decennial_insurance_name}
                          onChange={(e) =>
                            updateField(
                              "decennial_insurance_name",
                              e.target.value
                            )
                          }
                          className={inputClass}
                        />

                      </div>

                      <div>

                        <label
                          htmlFor="insurance-policy"
                          className={labelClass}
                        >
                          N° de Police Décennale
                        </label>

                        <input
                          id="insurance-policy"
                          type="text"
                          placeholder="Ex : POL-DEC-8849201"
                          value={settings.decennial_policy}
                          onChange={(e) =>
                            updateField(
                              "decennial_policy",
                              e.target.value
                            )
                          }
                          className={inputClass}
                        />

                      </div>

                    </div>

                  </div>

                  {/* BANQUE */}

                  <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200/70 space-y-3">

                    <div className="flex items-center gap-2 text-xs font-bold text-slate-800 uppercase">

                      <Landmark
                        size={16}
                        className="text-emerald-600"
                      />

                      Coordonnées Bancaires (RIB / Virement)

                    </div>

                    <div>

                      <label
                        htmlFor="company-iban"
                        className={labelClass}
                      >
                        IBAN
                      </label>

                      <input
                        id="company-iban"
                        type="text"
                        placeholder="FR76 1820 6002 0001 2345 6789 012"
                        value={settings.iban}
                        onChange={(e) =>
                          updateField(
                            "iban",
                            e.target.value
                          )
                        }
                        className={`${inputClass} font-mono`}
                      />

                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">

                      <div>

                        <label
                          htmlFor="company-bank"
                          className={labelClass}
                        >
                          Banque
                        </label>

                        <input
                          id="company-bank"
                          type="text"
                          placeholder="Ex : Crédit Agricole"
                          value={settings.bank_name}
                          onChange={(e) =>
                            updateField(
                              "bank_name",
                              e.target.value
                            )
                          }
                          className={inputClass}
                        />

                      </div>

                      <div>

                        <label
                          htmlFor="company-bic"
                          className={labelClass}
                        >
                          BIC / SWIFT
                        </label>

                        <input
                          id="company-bic"
                          type="text"
                          placeholder="AGRIFRPP"
                          value={settings.bic}
                          onChange={(e) =>
                            updateField(
                              "bic",
                              e.target.value
                            )
                          }
                          className={`${inputClass} font-mono`}
                        />

                      </div>

                    </div>

                  </div>

                </div>

              )}

            </>

          )}

          {/* ======================================== */}
          {/* FOOTER */}
          {/* ======================================== */}

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-100">

            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-xs font-bold text-slate-500 hover:text-slate-700"
            >
              Fermer
            </button>

            <button
              type="submit"
              disabled={saving || loading || !!error}
              className="
                px-6 py-2.5
                bg-blue-600
                hover:bg-blue-700
                disabled:bg-blue-300
                disabled:cursor-not-allowed
                text-white
                font-bold
                text-xs
                rounded-xl
                shadow-md
                transition
                flex items-center gap-2
              "
            >

              <Save size={14} />

              {saving
                ? "Enregistrement..."
                : "Enregistrer les paramètres"}

            </button>

          </div>

        </form>

      </div>
    </div>
  );
}