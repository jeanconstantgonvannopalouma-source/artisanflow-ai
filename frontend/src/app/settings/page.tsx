"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { supabase } from "@/lib/supabaseClient";
import {
  Building2, Save, CheckCircle, AlertCircle, Loader2,
  Shield, CreditCard, Scale, FileText, ArrowLeft
} from "lucide-react";

export default function SettingsPage() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);

  const [settings, setSettings] = useState({
    company_name: "",
    artisan_email: "",
    phone: "",
    address: "",
    postal_code: "",
    city: "",
    siret: "",
    legal_form: "SARL",
    rcs_city: "",
    insurance_name: "",
    insurance_policy: "",
    insurance_coverage: "France Métropolitaine",
    iban: "",
    bic: "",
    vat_default: 10,
    mediator_name: "Médiateur de la Consommation ANM BTP",
    mediator_url: "https://www.anm-conso.com",
  });

  useEffect(() => {
    async function loadSettings() {
      try {
        setLoading(true);
        const { data: { user } } = await supabase.auth.getUser();
        if (!user) throw new Error("Veuillez vous connecter pour accéder aux paramètres.");

        // Récupérer le tenant de l'utilisateur
        const { data: userData } = await supabase
          .from("users")
          .select("tenant_id")
          .eq("id", user.id)
          .single();

        const currentTenantId = userData?.tenant_id || user.user_metadata?.tenant_id;
        if (!currentTenantId) throw new Error("Aucun profil entreprise associé.");

        setTenantId(currentTenantId);

        // Charger les informations du tenant
        const { data: tenantData, error: tenantError } = await supabase
          .from("tenants")
          .select("*")
          .eq("id", currentTenantId)
          .single();

        if (tenantError && tenantError.code !== "PGRST116") throw tenantError;

        if (tenantData) {
          setSettings({
            company_name: tenantData.company_name || "",
            artisan_email: tenantData.artisan_email || user.email || "",
            phone: tenantData.phone || "",
            address: tenantData.address || "",
            postal_code: tenantData.postal_code || "",
            city: tenantData.city || "",
            siret: tenantData.siret || "",
            legal_form: tenantData.legal_form || "SARL",
            rcs_city: tenantData.rcs_city || "",
            insurance_name: tenantData.insurance_name || "",
            insurance_policy: tenantData.insurance_policy || "",
            insurance_coverage: tenantData.insurance_coverage || "France Métropolitaine",
            iban: tenantData.iban || "",
            bic: tenantData.bic || "",
            vat_default: tenantData.vat_default || 10,
            mediator_name: tenantData.mediator_name || "Médiateur de la Consommation ANM BTP",
            mediator_url: tenantData.mediator_url || "https://www.anm-conso.com",
          });
        }
      } catch (err: any) {
        setError(err.message || "Erreur de chargement des paramètres.");
      } finally {
        setLoading(false);
      }
    }

    loadSettings();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tenantId) return;

    setSaving(true);
    setError(null);
    setSuccess(false);

    try {
      const { error: updateError } = await supabase
        .from("tenants")
        .update({
          company_name: settings.company_name,
          artisan_email: settings.artisan_email,
          phone: settings.phone,
          address: settings.address,
          postal_code: settings.postal_code,
          city: settings.city,
          siret: settings.siret,
          legal_form: settings.legal_form,
          rcs_city: settings.rcs_city,
          insurance_name: settings.insurance_name,
          insurance_policy: settings.insurance_policy,
          insurance_coverage: settings.insurance_coverage,
          iban: settings.iban,
          bic: settings.bic,
          vat_default: settings.vat_default,
          mediator_name: settings.mediator_name,
          mediator_url: settings.mediator_url,
        })
        .eq("id", tenantId);

      if (updateError) throw updateError;

      setSuccess(true);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err: any) {
      setError(err.message || "Erreur lors de la sauvegarde.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
        <div className="text-center space-y-3">
          <Loader2 className="w-8 h-8 animate-spin text-blue-600 mx-auto" />
          <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">Chargement des paramètres...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Navigation retour */}
        <div className="flex items-center justify-between">
          <Link
            href="/workspace"
            className="inline-flex items-center gap-2 text-xs font-bold text-slate-600 hover:text-slate-900 transition"
          >
            <ArrowLeft size={16} />
            <span>Retour au Workspace</span>
          </Link>
        </div>

        {/* Header */}
        <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 bg-blue-50 text-blue-700 rounded-full text-xs font-bold mb-2">
              <Building2 size={14} />
              <span>Conformité Légale BTP 2027</span>
            </div>
            <h1 className="text-2xl font-black text-slate-900">Paramètres de l'Entreprise</h1>
            <p className="text-xs text-slate-500 mt-1">
              Ces informations sont automatiquement reportées sur tous vos devis, factures et exports PDF.
            </p>
          </div>

          <button
            type="submit"
            form="settings-form"
            disabled={saving}
            className="inline-flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold shadow-lg shadow-blue-500/20 transition disabled:opacity-50 shrink-0"
          >
            {saving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
            <span>{saving ? "Enregistrement..." : "Enregistrer les modifications"}</span>
          </button>
        </div>

        {/* Messages d'état */}
        {success && (
          <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-2xl flex items-center gap-2 text-emerald-800 text-xs font-semibold">
            <CheckCircle size={18} className="text-emerald-600 shrink-0" />
            <span>Paramètres enregistrés avec succès. Vos devis et factures sont à jour.</span>
          </div>
        )}

        {error && (
          <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl flex items-center gap-2 text-rose-700 text-xs font-semibold">
            <AlertCircle size={18} className="shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form id="settings-form" onSubmit={handleSave} className="space-y-6">
          {/* 1. Identité Juridique */}
          <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <FileText size={18} className="text-blue-600" />
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Identité Légale</h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Nom Commercial / Raison Sociale
                </label>
                <input
                  type="text"
                  required
                  value={settings.company_name}
                  onChange={(e) => setSettings({ ...settings, company_name: e.target.value })}
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Numéro SIRET (14 chiffres)
                </label>
                <input
                  type="text"
                  value={settings.siret}
                  onChange={(e) => setSettings({ ...settings, siret: e.target.value })}
                  placeholder="Ex: 849 123 456 00012"
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Forme Juridique
                </label>
                <select
                  value={settings.legal_form}
                  onChange={(e) => setSettings({ ...settings, legal_form: e.target.value })}
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="Auto-entrepreneur / Micro">Auto-entrepreneur / Micro-entreprise</option>
                  <option value="EI">Entreprise Individuelle (EI)</option>
                  <option value="SARL">SARL</option>
                  <option value="EURL">EURL</option>
                  <option value="SAS">SAS</option>
                  <option value="SASU">SASU</option>
                </select>
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Ville d'immatriculation RCS / RM
                </label>
                <input
                  type="text"
                  value={settings.rcs_city}
                  onChange={(e) => setSettings({ ...settings, rcs_city: e.target.value })}
                  placeholder="Ex: Paris"
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </div>

          {/* 2. Coordonnées de Contact & Chantier */}
          <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <Building2 size={18} className="text-blue-600" />
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Coordonnées de l'Atelier / Siège</h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Email Professionnel
                </label>
                <input
                  type="email"
                  value={settings.artisan_email}
                  onChange={(e) => setSettings({ ...settings, artisan_email: e.target.value })}
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Téléphone
                </label>
                <input
                  type="tel"
                  value={settings.phone}
                  onChange={(e) => setSettings({ ...settings, phone: e.target.value })}
                  placeholder="06 00 00 00 00"
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="sm:col-span-2">
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Adresse Postale
                </label>
                <input
                  type="text"
                  value={settings.address}
                  onChange={(e) => setSettings({ ...settings, address: e.target.value })}
                  placeholder="Numéro et nom de la voie"
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </div>

          {/* 3. Assurance Décennale Obligatoire BTP */}
          <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <Shield size={18} className="text-blue-600" />
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Assurance Responsabilité Décennale</h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Compagnie d'Assurance
                </label>
                <input
                  type="text"
                  value={settings.insurance_name}
                  onChange={(e) => setSettings({ ...settings, insurance_name: e.target.value })}
                  placeholder="Ex: AXA, SMA BTP, MAAF..."
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  Numéro de Police / Contrat
                </label>
                <input
                  type="text"
                  value={settings.insurance_policy}
                  onChange={(e) => setSettings({ ...settings, insurance_policy: e.target.value })}
                  placeholder="Ex: DEC-2025-998822"
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </div>

          {/* 4. Coordonnées Bancaires & Médiation */}
          <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <CreditCard size={18} className="text-blue-600" />
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Règlement & Médiation</h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  IBAN
                </label>
                <input
                  type="text"
                  value={settings.iban}
                  onChange={(e) => setSettings({ ...settings, iban: e.target.value })}
                  placeholder="FR76 1234 5678 9012 3456 7890 123"
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                  BIC
                </label>
                <input
                  type="text"
                  value={settings.bic}
                  onChange={(e) => setSettings({ ...settings, bic: e.target.value })}
                  placeholder="BNPAFRPP"
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="sm:col-span-2">
                <label className="block text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1 flex items-center gap-1">
                  <Scale size={12} className="text-blue-600" />
                  <span>Médiateur de la Consommation Obligatoire (Art. L.612-1 C. Conso)</span>
                </label>
                <input
                  type="text"
                  value={settings.mediator_name}
                  onChange={(e) => setSettings({ ...settings, mediator_name: e.target.value })}
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
