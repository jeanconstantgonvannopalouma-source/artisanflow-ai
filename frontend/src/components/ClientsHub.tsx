"use client";
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  Users, Search, PlusCircle, Phone, Mail, MapPin, Building2, User, 
  Euro, AlertTriangle, CheckCircle2, FileText, Receipt, Wrench, 
  ExternalLink, Navigation, MessageSquare, Edit3, X, Save, Clock
} from 'lucide-react';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
import { API_BASE } from '@/services/api';
interface ClientSummary {
  id: string;
  name: string;
  company_name?: string;
  first_name?: string;
  last_name?: string;
  email?: string;
  phone?: string;
  address?: string;
  postal_code?: string;
  city?: string;
  siret?: string;
  notes?: string;
  client_type?: string;
  invoices_count: number;
  quotes_count: number;
  total_invoiced: number;
  total_paid: number;
  unpaid_total: number;
}

interface Client360Detail {
  client: {
    id: string;
    name: string;
    company_name?: string;
    first_name?: string;
    last_name?: string;
    email?: string;
    phone?: string;
    address?: string;
    postal_code?: string;
    city?: string;
    siret?: string;
    notes?: string;
    client_type?: string;
    created_at?: string;
    financial_summary: {
      total_invoiced: number;
      total_paid: number;
      unpaid_total: number;
      invoices_count: number;
      quotes_count: number;
      interventions_count: number;
    };
  };
  quotes: Array<{
    id: string;
    number: string;
    date?: string;
    total_ttc: number;
    status: string;
  }>;
  invoices: Array<{
    id: string;
    number: string;
    date?: string;
    due_date?: string;
    total_ttc: number;
    is_paid: boolean;
    status: string;
  }>;
  interventions: Array<{
    id: string;
    title: string;
    intervention_type?: string;
    scheduled_date?: string;
    scheduled_time?: string;
    status: string;
    notes?: string;
  }>;
}

export default function ClientsHub() {
  const [clients, setClients] = useState<ClientSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [filterType, setFilterType] = useState<'all' | 'particulier' | 'pro' | 'unpaid'>('all');
  
  // Modal Nouveau Client
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [createForm, setCreateForm] = useState({
    name: '',
    client_type: 'particulier',
    email: '',
    phone: '',
    address: '',
    postal_code: '',
    city: '',
    siret: '',
    notes: ''
  });
  const [creating, setCreating] = useState(false);

  // Modal Vue 360°
  const [selectedClientId, setSelectedClientId] = useState<string | null>(null);
  const [detailData, setDetailData] = useState<Client360Detail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [activeDetailTab, setActiveDetailTab] = useState<'overview' | 'invoices' | 'quotes' | 'interventions'>('overview');
  
  // Edition inline dans la vue 360°
  const [isEditingNotes, setIsEditingNotes] = useState(false);
  const [editNotesText, setEditNotesText] = useState("");
  const [savingNotes, setSavingNotes] = useState(false);

  const fetchClients = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`${API_BASE}/clients/?tenant_id=${TENANT_ID}`);
      setClients(Array.isArray(res.data) ? res.data : []);
    } catch (e) {
      console.error("Erreur chargement clients:", e);
      setClients([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClients();
  }, []);

  const openClient360 = async (clientId: string) => {
    setSelectedClientId(clientId);
    setDetailLoading(true);
    setActiveDetailTab('overview');
    try {
      const res = await axios.get(`${API_BASE}/clients/${clientId}?tenant_id=${TENANT_ID}`);
      setDetailData(res.data);
      setEditNotesText(res.data.client.notes || "");
    } catch (e) {
      console.error("Erreur 360 client:", e);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleSaveNotes = async () => {
    if (!selectedClientId) return;
    try {
      setSavingNotes(true);
      await axios.put(`${API_BASE}/clients/${selectedClientId}`, {
        notes: editNotesText
      });
      setIsEditingNotes(false);
      if (detailData) {
        setDetailData({
          ...detailData,
          client: { ...detailData.client, notes: editNotesText }
        });
      }
      fetchClients();
    } catch (e) {
      console.error("Erreur mise à jour notes:", e);
    } finally {
      setSavingNotes(false);
    }
  };

  const handleCreateClient = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!createForm.name.trim()) return;
    try {
      setCreating(true);
      await axios.post(`${API_BASE}/clients/?tenant_id=${TENANT_ID}`, createForm);
      setShowCreateModal(false);
      setCreateForm({
        name: '',
        client_type: 'particulier',
        email: '',
        phone: '',
        address: '',
        postal_code: '',
        city: '',
        siret: '',
        notes: ''
      });
      fetchClients();
    } catch (e) {
      console.error("Erreur création client:", e);
      alert("Erreur lors de la création du client.");
    } finally {
      setCreating(false);
    }
  };

  const filteredClients = clients.filter(c => {
    const q = search.toLowerCase();
    const matchesSearch = 
      (c.name || '').toLowerCase().includes(q) ||
      (c.email || '').toLowerCase().includes(q) ||
      (c.phone || '').toLowerCase().includes(q) ||
      (c.city || '').toLowerCase().includes(q);

    if (!matchesSearch) return false;

    if (filterType === 'particulier') return (c.client_type || 'particulier').toLowerCase() === 'particulier';
    if (filterType === 'pro') return (c.client_type || '').toLowerCase() === 'pro' || (c.client_type || '').toLowerCase() === 'professionnel';
    if (filterType === 'unpaid') return c.unpaid_total > 0;
    return true;
  });

  const totalUnpaidAll = clients.reduce((sum, c) => sum + (c.unpaid_total || 0), 0);
  const totalInvoicedAll = clients.reduce((sum, c) => sum + (c.total_invoiced || 0), 0);

  return (
    <div className="space-y-6">
      {/* Top Banner KPI CRM */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center font-bold">
            <Users size={24} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Clients BTP</div>
            <div className="text-2xl font-black text-slate-900">{clients.length}</div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center font-bold">
            <Euro size={24} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Facturé</div>
            <div className="text-2xl font-black text-slate-900">{totalInvoicedAll.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €</div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs flex items-center gap-4">
          <div className={`w-12 h-12 rounded-xl flex items-center justify-center font-bold ${
            totalUnpaidAll > 0 ? 'bg-rose-50 text-rose-600' : 'bg-slate-50 text-slate-400'
          }`}>
            <AlertTriangle size={24} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Impayés Clients</div>
            <div className={`text-2xl font-black ${totalUnpaidAll > 0 ? 'text-rose-600' : 'text-slate-900'}`}>
              {totalUnpaidAll.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs flex items-center justify-between">
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Actions CRM</div>
            <div className="text-sm font-bold text-slate-800 mt-0.5">Ajout immédiat</div>
          </div>
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-bold px-4 py-2.5 rounded-xl shadow-md transition-all text-xs"
          >
            <PlusCircle size={16} />
            + Nouveau Client
          </button>
        </div>
      </div>

      {/* Barre d'outils & Recherche */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-100">
          <div>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
              <Users size={22} className="text-blue-600" />
              Hub Client 360° & Historique Chantier
            </h2>
            <p className="text-xs text-slate-500 mt-1">
              Consultez l'historique complet des devis, factures, encours et fiches techniques par client.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-3 w-full md:w-auto">
            {/* Barre de recherche */}
            <div className="relative w-full sm:w-64">
              <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                placeholder="Nom, téléphone, ville..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full pl-10 pr-4 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all placeholder:text-slate-400"
              />
            </div>

            {/* Filtres de statut */}
            <div className="flex bg-slate-100 p-1 rounded-xl w-full sm:w-auto text-xs font-semibold">
              <button
                onClick={() => setFilterType('all')}
                className={`flex-1 sm:flex-none px-3 py-1.5 rounded-lg transition ${filterType === 'all' ? 'bg-white shadow-xs text-blue-700' : 'text-slate-600 hover:text-slate-900'}`}
              >
                Tous ({clients.length})
              </button>
              <button
                onClick={() => setFilterType('particulier')}
                className={`flex-1 sm:flex-none px-3 py-1.5 rounded-lg transition ${filterType === 'particulier' ? 'bg-white shadow-xs text-blue-700' : 'text-slate-600 hover:text-slate-900'}`}
              >
                Particuliers
              </button>
              <button
                onClick={() => setFilterType('pro')}
                className={`flex-1 sm:flex-none px-3 py-1.5 rounded-lg transition ${filterType === 'pro' ? 'bg-white shadow-xs text-blue-700' : 'text-slate-600 hover:text-slate-900'}`}
              >
                B2B Pros
              </button>
              <button
                onClick={() => setFilterType('unpaid')}
                className={`flex-1 sm:flex-none px-3 py-1.5 rounded-lg transition ${filterType === 'unpaid' ? 'bg-rose-50 text-rose-700 font-bold' : 'text-slate-600 hover:text-slate-900'}`}
              >
                Impayés
              </button>
            </div>
          </div>
        </div>

        {/* Grille des Clients */}
        {loading ? (
          <div className="py-16 text-center text-slate-400 text-sm">Chargement du répertoire client...</div>
        ) : filteredClients.length === 0 ? (
          <div className="py-16 text-center text-slate-400">
            <Users size={40} className="mx-auto text-slate-300 mb-3" />
            <p className="font-bold text-slate-700 text-sm">Aucun client correspondant</p>
            <p className="text-xs text-slate-400 mt-1">Créez un nouveau client ou uploadez un devis/facture.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 pt-6">
            {filteredClients.map((client) => {
              const isPro = client.client_type?.toLowerCase() === 'professionnel' || client.client_type?.toLowerCase() === 'pro';
              const hasUnpaid = (client.unpaid_total || 0) > 0;
              const mapsUrl = client.address ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${client.address} ${client.postal_code || ''} ${client.city || ''}`)}` : null;
              const phoneClean = (client.phone || '').replace(/[^0-9+]/g, '');
              const whatsappUrl = phoneClean ? `https://wa.me/${phoneClean.startsWith('0') ? '33' + phoneClean.slice(1) : phoneClean}` : null;

              return (
                <div
                  key={client.id}
                  onClick={() => openClient360(client.id)}
                  className="bg-white rounded-2xl border border-slate-200 hover:border-blue-400 hover:shadow-lg transition-all p-5 flex flex-col justify-between cursor-pointer group relative overflow-hidden"
                >
                  {hasUnpaid && (
                    <div className="absolute top-0 right-0 bg-rose-600 text-white text-[10px] font-bold px-3 py-0.5 rounded-bl-lg tracking-wider">
                      IMPAYÉ : {client.unpaid_total.toFixed(2)} €
                    </div>
                  )}

                  <div>
                    {/* Header Carte */}
                    <div className="flex items-start justify-between gap-2 mb-3">
                      <div>
                        <h3 className="font-bold text-slate-900 text-base group-hover:text-blue-600 transition-colors">
                          {client.name}
                        </h3>
                        <div className="flex items-center gap-2 mt-1">
                          <span className={`inline-flex items-center gap-1 text-[11px] font-bold px-2.5 py-0.5 rounded-md ${
                            isPro ? 'bg-purple-50 text-purple-700 border border-purple-200/60' : 'bg-slate-100 text-slate-700'
                          }`}>
                            {isPro ? <Building2 size={12} /> : <User size={12} />}
                            {isPro ? 'Professionnel B2B' : 'Particulier'}
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Coordonnées & Boutons d'Action Rapide */}
                    <div className="space-y-2 py-3 border-y border-slate-100 text-xs text-slate-600">
                      {client.phone && (
                        <div className="flex items-center justify-between">
                          <span className="flex items-center gap-2 text-slate-800 font-mono font-medium">
                            <Phone size={13} className="text-slate-400" />
                            {client.phone}
                          </span>
                          <div className="flex items-center gap-1.5" onClick={(e) => e.stopPropagation()}>
                            <a
                              href={`tel:${client.phone}`}
                              title="Appeler"
                              className="p-1.5 bg-slate-100 hover:bg-blue-50 text-slate-700 hover:text-blue-600 rounded-lg transition"
                            >
                              <Phone size={13} />
                            </a>
                            {whatsappUrl && (
                              <a
                                href={whatsappUrl}
                                target="_blank"
                                rel="noreferrer"
                                title="Message WhatsApp"
                                className="p-1.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 rounded-lg transition"
                              >
                                <MessageSquare size={13} />
                              </a>
                            )}
                          </div>
                        </div>
                      )}

                      {client.email && (
                        <div className="flex items-center justify-between">
                          <span className="flex items-center gap-2 text-slate-700 truncate max-w-[200px]" title={client.email}>
                            <Mail size={13} className="text-slate-400 flex-shrink-0" />
                            <span className="truncate">{client.email}</span>
                          </span>
                          <a
                            href={`mailto:${client.email}`}
                            onClick={(e) => e.stopPropagation()}
                            title="Envoyer un email"
                            className="p-1.5 bg-slate-100 hover:bg-blue-50 text-slate-700 hover:text-blue-600 rounded-lg transition"
                          >
                            <Mail size={13} />
                          </a>
                        </div>
                      )}

                      {client.address && (
                        <div className="flex items-center justify-between">
                          <span className="flex items-start gap-2 text-slate-500 line-clamp-1">
                            <MapPin size={13} className="text-slate-400 flex-shrink-0 mt-0.5" />
                            <span>{client.address} {client.postal_code} {client.city}</span>
                          </span>
                          {mapsUrl && (
                            <a
                              href={mapsUrl}
                              target="_blank"
                              rel="noreferrer"
                              onClick={(e) => e.stopPropagation()}
                              title="Navigation GPS"
                              className="p-1.5 bg-blue-50 hover:bg-blue-100 text-blue-700 rounded-lg transition flex-shrink-0"
                            >
                              <Navigation size={13} />
                            </a>
                          )}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Synthèse financière bas de carte */}
                  <div className="pt-3 flex items-center justify-between text-xs">
                    <div>
                      <span className="text-slate-400 text-[11px] block">Facturé / Réglé</span>
                      <span className="font-bold text-slate-800">
                        {client.total_invoiced.toFixed(2)} €
                      </span>
                    </div>

                    <div className="flex items-center gap-1.5 font-bold text-blue-600 group-hover:translate-x-1 transition-transform">
                      <span>Vue 360°</span>
                      <ExternalLink size={14} />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* MODAL VUE 360° DU CLIENT */}
      {selectedClientId && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-in fade-in duration-150">
          <div className="bg-white rounded-3xl max-w-3xl w-full max-h-[90vh] overflow-y-auto shadow-2xl border border-slate-100 flex flex-col">
            
            {/* Header Modal */}
            <div className="p-6 border-b border-slate-100 flex items-start justify-between bg-slate-50/70">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-2xl font-black text-slate-900">
                    {detailData?.client.name || 'Fiche Client 360°'}
                  </h3>
                  <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
                    detailData?.client.client_type === 'pro' ? 'bg-purple-100 text-purple-800' : 'bg-blue-100 text-blue-800'
                  }`}>
                    {detailData?.client.client_type === 'pro' ? 'Professionnel B2B' : 'Particulier'}
                  </span>
                </div>
                <p className="text-xs text-slate-500 mt-1">
                  ID: <span className="font-mono">{detailData?.client.id}</span>
                </p>
              </div>

              <button
                onClick={() => setSelectedClientId(null)}
                className="p-2 text-slate-400 hover:text-slate-700 hover:bg-slate-200/50 rounded-xl transition"
              >
                <X size={20} />
              </button>
            </div>

            {detailLoading || !detailData ? (
              <div className="py-20 text-center text-slate-400 text-sm">Chargement de l'historique 360°...</div>
            ) : (
              <div className="p-6 space-y-6">
                
                {/* 4 Cartes KPI du Client */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="bg-slate-50 p-3.5 rounded-xl border border-slate-200/60">
                    <span className="text-[10px] font-bold text-slate-400 uppercase">Total Devis</span>
                    <div className="text-lg font-black text-slate-800 mt-0.5">{detailData.quotes.length}</div>
                  </div>
                  <div className="bg-slate-50 p-3.5 rounded-xl border border-slate-200/60">
                    <span className="text-[10px] font-bold text-slate-400 uppercase">Total Facturé</span>
                    <div className="text-lg font-black text-slate-800 mt-0.5">
                      {detailData.client.financial_summary.total_invoiced.toFixed(2)} €
                    </div>
                  </div>
                  <div className="bg-emerald-50/60 p-3.5 rounded-xl border border-emerald-200/60">
                    <span className="text-[10px] font-bold text-emerald-700 uppercase">Encaissé</span>
                    <div className="text-lg font-black text-emerald-700 mt-0.5">
                      {detailData.client.financial_summary.total_paid.toFixed(2)} €
                    </div>
                  </div>
                  <div className={`p-3.5 rounded-xl border ${
                    detailData.client.financial_summary.unpaid_total > 0
                      ? 'bg-rose-50 border-rose-200 text-rose-700'
                      : 'bg-slate-50 border-slate-200 text-slate-800'
                  }`}>
                    <span className="text-[10px] font-bold uppercase">Reste Dû</span>
                    <div className="text-lg font-black mt-0.5">
                      {detailData.client.financial_summary.unpaid_total.toFixed(2)} €
                    </div>
                  </div>
                </div>

                {/* Coordonnées & Accès Chantier */}
                <div className="bg-slate-50/60 p-4 rounded-2xl border border-slate-200/70 space-y-3">
                  <div className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center justify-between">
                    <span>Accès Chantier & Coordonnées</span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                    <div className="flex items-center gap-2">
                      <Phone size={14} className="text-blue-600" />
                      <span className="text-slate-500">Tél :</span>
                      <span className="font-mono font-bold text-slate-900">{detailData.client.phone || 'Non renseigné'}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Mail size={14} className="text-blue-600" />
                      <span className="text-slate-500">Email :</span>
                      <span className="font-bold text-slate-900 truncate">{detailData.client.email || 'Non renseigné'}</span>
                    </div>
                    <div className="flex items-start gap-2 sm:col-span-2">
                      <MapPin size={14} className="text-blue-600 mt-0.5 flex-shrink-0" />
                      <span className="text-slate-500">Adresse :</span>
                      <span className="font-bold text-slate-900">
                        {detailData.client.address ? `${detailData.client.address}, ${detailData.client.postal_code || ''} ${detailData.client.city || ''}` : 'Non renseignée'}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Notes & Fiche Technique Équipement */}
                <div className="bg-amber-50/40 p-4 rounded-2xl border border-amber-200/70">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-bold text-amber-900 uppercase tracking-wider flex items-center gap-1.5">
                      <Wrench size={14} className="text-amber-700" />
                      Notes Techniques Chantier & Équipements
                    </span>
                    {!isEditingNotes ? (
                      <button
                        onClick={() => setIsEditingNotes(true)}
                        className="text-xs font-bold text-amber-800 hover:text-amber-950 flex items-center gap-1 bg-amber-100/80 px-2.5 py-1 rounded-lg"
                      >
                        <Edit3 size={13} />
                        Modifier
                      </button>
                    ) : (
                      <button
                        onClick={handleSaveNotes}
                        disabled={savingNotes}
                        className="text-xs font-bold text-white bg-amber-700 hover:bg-amber-800 flex items-center gap-1 px-3 py-1 rounded-lg shadow-xs"
                      >
                        <Save size={13} />
                        {savingNotes ? 'Enregistrement...' : 'Enregistrer'}
                      </button>
                    )}
                  </div>

                  {isEditingNotes ? (
                    <textarea
                      value={editNotesText}
                      onChange={(e) => setEditNotesText(e.target.value)}
                      placeholder="Ex: Chaudière Saunier Duval ThemaPlus installée en 2021. Code porte: 45A12. Bouteille de gaz sous abri extérieur."
                      rows={3}
                      className="w-full p-2.5 bg-white border border-amber-300 rounded-xl text-xs font-medium focus:ring-2 focus:ring-amber-500 focus:outline-none"
                    />
                  ) : (
                    <p className="text-xs text-amber-950/80 italic">
                      {detailData.client.notes || "Aucune consigne technique renseignée (digicode, marque de chaudière, emplacement compteur d'eau...)."}
                    </p>
                  )}
                </div>

                {/* Onglets Historique (Factures, Devis, Interventions) */}
                <div>
                  <div className="flex border-b border-slate-200 text-xs font-bold">
                    <button
                      onClick={() => setActiveDetailTab('invoices')}
                      className={`pb-3 px-4 border-b-2 flex items-center gap-1.5 transition ${
                        activeDetailTab === 'invoices' || activeDetailTab === 'overview'
                          ? 'border-blue-600 text-blue-600'
                          : 'border-transparent text-slate-500 hover:text-slate-800'
                      }`}
                    >
                      <Receipt size={14} />
                      Factures ({detailData.invoices.length})
                    </button>
                    <button
                      onClick={() => setActiveDetailTab('quotes')}
                      className={`pb-3 px-4 border-b-2 flex items-center gap-1.5 transition ${
                        activeDetailTab === 'quotes'
                          ? 'border-blue-600 text-blue-600'
                          : 'border-transparent text-slate-500 hover:text-slate-800'
                      }`}
                    >
                      <FileText size={14} />
                      Devis ({detailData.quotes.length})
                    </button>
                    <button
                      onClick={() => setActiveDetailTab('interventions')}
                      className={`pb-3 px-4 border-b-2 flex items-center gap-1.5 transition ${
                        activeDetailTab === 'interventions'
                          ? 'border-blue-600 text-blue-600'
                          : 'border-transparent text-slate-500 hover:text-slate-800'
                      }`}
                    >
                      <Clock size={14} />
                      Interventions ({detailData.interventions.length})
                    </button>
                  </div>

                  {/* Contenu Onglet Factures */}
                  {(activeDetailTab === 'invoices' || activeDetailTab === 'overview') && (
                    <div className="pt-4">
                      {detailData.invoices.length === 0 ? (
                        <div className="text-center py-6 text-xs text-slate-400">Aucune facture émise pour ce client.</div>
                      ) : (
                        <div className="space-y-2">
                          {detailData.invoices.map((inv) => (
                            <div key={inv.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-xl border border-slate-100 text-xs">
                              <div>
                                <span className="font-bold text-slate-900">{inv.number}</span>
                                <span className="text-slate-400 text-[11px] ml-2">{inv.date || 'Date non spécifiée'}</span>
                              </div>
                              <div className="flex items-center gap-3">
                                <span className="font-mono font-bold text-slate-900">{inv.total_ttc.toFixed(2)} €</span>
                                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                  inv.is_paid ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'
                                }`}>
                                  {inv.is_paid ? 'Payée' : 'À régler'}
                                </span>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Contenu Onglet Devis */}
                  {activeDetailTab === 'quotes' && (
                    <div className="pt-4">
                      {detailData.quotes.length === 0 ? (
                        <div className="text-center py-6 text-xs text-slate-400">Aucun devis créé pour ce client.</div>
                      ) : (
                        <div className="space-y-2">
                          {detailData.quotes.map((q) => (
                            <div key={q.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-xl border border-slate-100 text-xs">
                              <div>
                                <span className="font-bold text-slate-900">{q.number}</span>
                                <span className="text-slate-400 text-[11px] ml-2">{q.date || 'Date non spécifiée'}</span>
                              </div>
                              <div className="flex items-center gap-3">
                                <span className="font-mono font-bold text-slate-900">{q.total_ttc.toFixed(2)} €</span>
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-100 text-blue-800">
                                  {q.status}
                                </span>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Contenu Onglet Interventions */}
                  {activeDetailTab === 'interventions' && (
                    <div className="pt-4">
                      {detailData.interventions.length === 0 ? (
                        <div className="text-center py-6 text-xs text-slate-400">Aucune intervention programmée.</div>
                      ) : (
                        <div className="space-y-2">
                          {detailData.interventions.map((it) => (
                            <div key={it.id} className="p-3 bg-slate-50 rounded-xl border border-slate-100 text-xs">
                              <div className="flex items-center justify-between">
                                <span className="font-bold text-slate-900">{it.title}</span>
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-200 text-slate-800">{it.status}</span>
                              </div>
                              <div className="text-[11px] text-slate-500 mt-1">
                                {it.scheduled_date} à {it.scheduled_time || '09:00'}
                              </div>
                              {it.notes && <p className="text-[11px] italic text-slate-400 mt-1">"{it.notes}"</p>}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>

              </div>
            )}

            {/* Footer Modal */}
            <div className="p-4 border-t border-slate-100 bg-slate-50/70 flex justify-end">
              <button
                onClick={() => setSelectedClientId(null)}
                className="px-5 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 rounded-xl text-xs font-bold transition"
              >
                Fermer
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL CRÉATION NOUVEAU CLIENT */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-in fade-in duration-150">
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-100">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-black text-slate-900 flex items-center gap-2">
                <User size={20} className="text-blue-600" />
                Nouveau Client BTP
              </h3>
              <button onClick={() => setShowCreateModal(false)} className="text-slate-400 hover:text-slate-700">
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleCreateClient} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Nom Complet / Raison Sociale *</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: Jean Dupont ou SCI Les Oliviers"
                  value={createForm.name}
                  onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Type de Client</label>
                  <select
                    value={createForm.client_type}
                    onChange={(e) => setCreateForm({ ...createForm, client_type: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium bg-white focus:outline-none"
                  >
                    <option value="particulier">Particulier</option>
                    <option value="pro">Professionnel (B2B)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Téléphone</label>
                  <input
                    type="tel"
                    placeholder="06 12 34 56 78"
                    value={createForm.phone}
                    onChange={(e) => setCreateForm({ ...createForm, phone: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Email (pour devis & relances)</label>
                <input
                  type="email"
                  placeholder="client@email.fr"
                  value={createForm.email}
                  onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Adresse Chantier / Facturation</label>
                <input
                  type="text"
                  placeholder="14 Rue des Lilas"
                  value={createForm.address}
                  onChange={(e) => setCreateForm({ ...createForm, address: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Code Postal</label>
                  <input
                    type="text"
                    placeholder="75011"
                    value={createForm.postal_code}
                    onChange={(e) => setCreateForm({ ...createForm, postal_code: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Ville</label>
                  <input
                    type="text"
                    placeholder="Paris"
                    value={createForm.city}
                    onChange={(e) => setCreateForm({ ...createForm, city: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Notes Techniques & Consignes d'Accès</label>
                <textarea
                  rows={2}
                  placeholder="Ex: Digicode A142, chaudière Frisquet dans la buanderie..."
                  value={createForm.notes}
                  onChange={(e) => setCreateForm({ ...createForm, notes: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 text-xs font-bold text-slate-400 hover:text-slate-600"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-md transition"
                >
                  {creating ? 'Création...' : 'Enregistrer le client'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
