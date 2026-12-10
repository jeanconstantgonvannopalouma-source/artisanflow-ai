"use client";
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  Building2, Euro, ShieldCheck, Landmark, Save, CheckCircle2, 
  X, AlertCircle, Percent, Phone, Mail, MapPin, Wrench
} from 'lucide-react';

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

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
import { API_BASE } from '@/services/api';
export default function CompanySettingsModal({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  const [activeTab, setActiveTab] = useState<'general' | 'pricing' | 'legal'>('pricing');
  const [settings, setSettings] = useState<CompanySettings>({
    company_name: '',
    trade: 'Plomberie - Chauffage',
    hourly_rate_ht: 65.0,
    margin_target_pct: 35.0,
    default_vat_rate: 10.0,
    address: '',
    phone: '',
    email: '',
    siren: '',
    siret: '',
    rcs_city: '',
    vat_number: '',
    decennial_insurance_name: '',
    decennial_policy: '',
    decennial_coverage_area: 'France Métropolitaine',
    bank_name: '',
    iban: '',
    bic: '',
    google_review_url: ''
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);

  useEffect(() => {
    if (isOpen) {
      fetchSettings();
    }
  }, [isOpen]);

  const fetchSettings = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`${API_BASE}/settings/?tenant_id=${TENANT_ID}`);
      if (res.data) {
        setSettings({
          company_name: res.data.company_name || '',
          trade: res.data.trade || 'Plomberie - Chauffage',
          hourly_rate_ht: parseFloat(res.data.hourly_rate_ht) || 65.0,
          margin_target_pct: parseFloat(res.data.margin_target_pct) || 35.0,
          default_vat_rate: parseFloat(res.data.default_vat_rate) || 10.0,
          address: res.data.address || '',
          phone: res.data.phone || '',
          email: res.data.email || '',
          siren: res.data.siren || '',
          siret: res.data.siret || '',
          rcs_city: res.data.rcs_city || '',
          vat_number: res.data.vat_number || '',
          decennial_insurance_name: res.data.decennial_insurance_name || '',
          decennial_policy: res.data.decennial_policy || '',
          decennial_coverage_area: res.data.decennial_coverage_area || 'France Métropolitaine',
          bank_name: res.data.bank_name || '',
          iban: res.data.iban || '',
          bic: res.data.bic || '',
          google_review_url: res.data.google_review_url || ''
        });
      }
    } catch (e) {
      console.error("Erreur chargement paramètres:", e);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await axios.put(`${API_BASE}/settings/?tenant_id=${TENANT_ID}`, settings);
      setSavedSuccess(true);
      window.dispatchEvent(new Event('refreshDashboard'));
      setTimeout(() => {
        setSavedSuccess(false);
        onClose();
      }, 1200);
    } catch (e) {
      console.error("Erreur sauvegarde paramètres:", e);
      alert("Erreur lors de la sauvegarde.");
    } finally {
      setSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-xs p-4 overflow-y-auto animate-in fade-in duration-150">
      <div className="bg-white rounded-3xl shadow-2xl max-w-2xl w-full overflow-hidden border border-slate-100 my-8">
        
        {/* Header Modal */}
        <div className="p-6 bg-slate-900 text-white flex justify-between items-center">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-blue-600 rounded-xl text-white">
              <Building2 size={22} />
            </div>
            <div>
              <h3 className="font-bold text-lg text-white">Paramètres & Tarifs de l'Entreprise</h3>
              <p className="text-xs text-slate-400">Mentions légales BTP obligatoires appliquées sur devis, factures et relances.</p>
            </div>
          </div>
          <button onClick={onClose} className="p-2 text-slate-400 hover:text-white rounded-xl transition">
            <X size={20} />
          </button>
        </div>

        {/* Navigation Onglets */}
        <div className="flex border-b border-slate-100 bg-slate-50/70 px-6 pt-3 text-xs font-bold gap-4">
          <button
            type="button"
            onClick={() => setActiveTab('pricing')}
            className={`pb-3 px-2 border-b-2 flex items-center gap-2 transition ${
              activeTab === 'pricing' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Euro size={15} />
            Tarifs & Marges BTP
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('general')}
            className={`pb-3 px-2 border-b-2 flex items-center gap-2 transition ${
              activeTab === 'general' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Building2 size={15} />
            Identité & Coordonnées
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('legal')}
            className={`pb-3 px-2 border-b-2 flex items-center gap-2 transition ${
              activeTab === 'legal' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <ShieldCheck size={15} />
            Décennale & Banque
          </button>
        </div>

        <form onSubmit={handleSave} className="p-6 space-y-4">
          {savedSuccess && (
            <div className="p-3.5 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-xs font-bold flex items-center gap-2">
              <CheckCircle2 size={16} className="text-emerald-600" />
              Paramètres enregistrés ! Vos documents PDF et devis sont synchronisés en direct.
            </div>
          )}

          {/* ONGLET 1 : TARIFS & MARGES */}
          {activeTab === 'pricing' && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-amber-50/50 p-4 rounded-2xl border border-amber-200/60 space-y-2">
                  <label className="flex items-center gap-1.5 text-xs font-bold text-amber-900 uppercase">
                    <Euro size={14} className="text-amber-700" />
                    Taux Horaire Main d'Œuvre
                  </label>
                  <div className="relative">
                    <input
                      type="number"
                      step="0.5"
                      required
                      value={settings.hourly_rate_ht}
                      onChange={(e) => setSettings({ ...settings, hourly_rate_ht: parseFloat(e.target.value) || 0 })}
                      className="w-full bg-white border border-amber-300 rounded-xl px-3 py-2.5 text-xl font-black text-amber-950 focus:ring-2 focus:ring-amber-500 focus:outline-none"
                    />
                    <span className="absolute right-3 top-3 text-xs font-bold text-slate-400">€ HT / heure</span>
                  </div>
                  <p className="text-[11px] text-slate-500">
                    Tarif appliqué automatiquement par l'IA lors de la dictée vocale des chantiers.
                  </p>
                </div>

                <div className="bg-emerald-50/50 p-4 rounded-2xl border border-emerald-200/60 space-y-2">
                  <label className="flex items-center gap-1.5 text-xs font-bold text-emerald-900 uppercase">
                    <Percent size={14} className="text-emerald-700" />
                    Marge Cible Matériaux
                  </label>
                  <div className="relative">
                    <input
                      type="number"
                      step="1"
                      required
                      value={settings.margin_target_pct}
                      onChange={(e) => setSettings({ ...settings, margin_target_pct: parseFloat(e.target.value) || 0 })}
                      className="w-full bg-white border border-emerald-300 rounded-xl px-3 py-2.5 text-xl font-black text-emerald-950 focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                    />
                    <span className="absolute right-3 top-3 text-xs font-bold text-slate-400">% de marge</span>
                  </div>
                  <p className="text-[11px] text-slate-500">
                    Marge brute calculée pour vous alerter sur la rentabilité des chantiers.
                  </p>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Taux de TVA par défaut (Rénovation BTP)</label>
                <select
                  value={settings.default_vat_rate}
                  onChange={(e) => setSettings({ ...settings, default_vat_rate: parseFloat(e.target.value) || 10.0 })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium bg-white focus:outline-none"
                >
                  <option value={10.0}>10.0% (Taux réduit travaux d'amélioration & rénovation)</option>
                  <option value={5.5}>5.5% (Taux super-réduit transition énergétique)</option>
                  <option value={20.0}>20.0% (Taux normal neuf & locaux commerciaux)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Lien Collecte Avis Google 5★</label>
                <input
                  type="text"
                  placeholder="https://g.page/r/..."
                  value={settings.google_review_url}
                  onChange={(e) => setSettings({ ...settings, google_review_url: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium font-mono focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>
            </div>
          )}

          {/* ONGLET 2 : IDENTITÉ & COORDONNÉES */}
          {activeTab === 'general' && (
            <div className="space-y-3.5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Raison Sociale / Nom Entreprise *</label>
                  <input
                    type="text"
                    required
                    value={settings.company_name}
                    onChange={(e) => setSettings({ ...settings, company_name: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-bold focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Corps de Métier / Spécialité</label>
                  <input
                    type="text"
                    value={settings.trade}
                    onChange={(e) => setSettings({ ...settings, trade: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Numéro SIRET</label>
                  <input
                    type="text"
                    value={settings.siret}
                    onChange={(e) => setSettings({ ...settings, siret: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-mono font-medium focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">N° TVA Intracommunautaire</label>
                  <input
                    type="text"
                    value={settings.vat_number}
                    onChange={(e) => setSettings({ ...settings, vat_number: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-mono font-medium focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Adresse Siège Social</label>
                <input
                  type="text"
                  value={settings.address}
                  onChange={(e) => setSettings({ ...settings, address: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Téléphone Professionnel</label>
                  <input
                    type="text"
                    value={settings.phone}
                    onChange={(e) => setSettings({ ...settings, phone: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Email de Contact</label>
                  <input
                    type="email"
                    value={settings.email}
                    onChange={(e) => setSettings({ ...settings, email: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none"
                  />
                </div>
              </div>
            </div>
          )}

          {/* ONGLET 3 : ASSURANCE DÉCENNALE & BANQUE */}
          {activeTab === 'legal' && (
            <div className="space-y-4">
              <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200/70 space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold text-slate-800 uppercase">
                  <ShieldCheck size={16} className="text-blue-600" />
                  Assurance Garantie Décennale (Obligatoire Loi Spinetta)
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">Compagnie d'Assurance</label>
                    <input
                      type="text"
                      placeholder="Ex: AXA Assurances Pro"
                      value={settings.decennial_insurance_name}
                      onChange={(e) => setSettings({ ...settings, decennial_insurance_name: e.target.value })}
                      className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">N° de Police Décennale</label>
                    <input
                      type="text"
                      placeholder="Ex: POL-DEC-8849201"
                      value={settings.decennial_policy}
                      onChange={(e) => setSettings({ ...settings, decennial_policy: e.target.value })}
                      className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-mono font-medium bg-white focus:outline-none"
                    />
                  </div>
                </div>
              </div>

              <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200/70 space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold text-slate-800 uppercase">
                  <Landmark size={16} className="text-emerald-600" />
                  Coordonnées Bancaires (RIB / Virement)
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">IBAN</label>
                  <input
                    type="text"
                    placeholder="FR76 1820 6002 0001 2345 6789 012"
                    value={settings.iban}
                    onChange={(e) => setSettings({ ...settings, iban: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-mono font-bold bg-white focus:outline-none"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">Banque</label>
                    <input
                      type="text"
                      placeholder="Ex: Crédit Agricole"
                      value={settings.bank_name}
                      onChange={(e) => setSettings({ ...settings, bank_name: e.target.value })}
                      className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">BIC / SWIFT</label>
                    <input
                      type="text"
                      placeholder="AGRIFRPP"
                      value={settings.bic}
                      onChange={(e) => setSettings({ ...settings, bic: e.target.value })}
                      className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-mono font-medium bg-white focus:outline-none"
                    />
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Boutons Footer */}
          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-100">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-xs font-bold text-slate-400 hover:text-slate-600"
            >
              Fermer
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-md transition flex items-center gap-2"
            >
              <Save size={14} />
              {saving ? 'Enregistrement...' : 'Enregistrer les paramètres'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
