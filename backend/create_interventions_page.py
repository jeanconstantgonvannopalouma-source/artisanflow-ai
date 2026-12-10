import os

interventions_page_path = os.path.join("..", "frontend", "src", "app", "interventions", "page.tsx")
os.makedirs(os.path.dirname(interventions_page_path), exist_ok=True)

code = '''"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";
import {
  Calendar, Clock, MapPin, Phone, Camera, CheckCircle, AlertCircle,
  FileText, Share2, Plus, ArrowRight, UserCheck, ShieldCheck, ChevronRight, X
} from "lucide-react";
import SignaturePad from "@/components/SignaturePad";

const API_BASE = "http://127.0.0.1:8000/api/v1";
const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface PhotoItem {
  id: string;
  url: string;
  caption: string;
  timestamp: string;
}

interface Intervention {
  id: string;
  client_name: string;
  client_phone: string;
  address: string;
  title: string;
  intervention_type: string;
  scheduled_date: string;
  scheduled_time: string;
  status: string;
  notes: string;
  quote_id?: string;
  quote_number?: string;
  total_ttc?: number;
  invoice_id?: string;
  before_photos: PhotoItem[];
  after_photos: PhotoItem[];
  signature_data?: string;
  signer_name?: string;
  signed_at?: string;
}

export default function InterventionsPage() {
  const [interventions, setInterventions] = useState<Intervention[]>([]);
  const [activeIntervention, setActiveIntervention] = useState<Intervention | null>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("all");
  const [signerName, setSignerName] = useState("");
  const [showNewModal, setShowNewModal] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newClient, setNewClient] = useState("");
  const [newPhone, setNewPhone] = useState("");
  const [newAddress, setNewAddress] = useState("");
  const [newType, setNewType] = useState("Dépannage");
  const [newDate, setNewDate] = useState(new Date().toISOString().split("T")[0]);
  const [newTime, setNewTime] = useState("09:00");

  const fetchInterventions = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`${API_BASE}/interventions/`, {
        params: { tenant_id: TENANT_ID }
      });
      setInterventions(res.data);
      if (activeIntervention) {
        const updated = res.data.find((i: Intervention) => i.id === activeIntervention.id);
        if (updated) setActiveIntervention(updated);
      }
    } catch (err) {
      console.error("Erreur chargement interventions", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInterventions();
  }, []);

  const handleCreateIntervention = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await axios.post(`${API_BASE}/interventions/?tenant_id=${TENANT_ID}`, {
        client_name: newClient,
        client_phone: newPhone,
        address: newAddress,
        title: newTitle,
        intervention_type: newType,
        scheduled_date: newDate,
        scheduled_time: newTime
      });
      setShowNewModal(false);
      setNewTitle("");
      setNewClient("");
      setNewPhone("");
      setNewAddress("");
      fetchInterventions();
    } catch (err) {
      alert("Erreur lors de la création de l'intervention");
    }
  };

  const handlePhotoUpload = async (e: React.ChangeEvent<HTMLInputElement>, photoType: "before" | "after") => {
    if (!activeIntervention || !e.target.files?.[0]) return;
    const file = e.target.files[0];
    const reader = new FileReader();
    reader.onload = async () => {
      const base64 = reader.result as string;
      try {
        await axios.post(`${API_BASE}/interventions/${activeIntervention.id}/photos`, {
          photo_type: photoType,
          photo_url: base64,
          caption: photoType === "before" ? "Avant intervention" : "Fin de chantier"
        });
        fetchInterventions();
      } catch (err) {
        alert("Erreur envoi photo");
      }
    };
    reader.readAsDataURL(file);
  };

  const handleSaveSignature = async (sigDataUrl: string) => {
    if (!activeIntervention) return;
    try {
      await axios.post(`${API_BASE}/interventions/${activeIntervention.id}/sign`, {
        signature_data: sigDataUrl,
        signer_name: signerName || activeIntervention.client_name
      });
      alert("🎉 PV de réception validé et signé ! Chantier clôturé avec succès.");
      fetchInterventions();
    } catch (err) {
      alert("Erreur lors de la validation de la signature");
    }
  };

  const handleConvertToInvoice = async () => {
    if (!activeIntervention) return;
    try {
      const res = await axios.post(`${API_BASE}/interventions/${activeIntervention.id}/convert-to-final-invoice?tenant_id=${TENANT_ID}`);
      alert(`✅ ${res.data.message}`);
      fetchInterventions();
    } catch (err) {
      alert("Erreur génération de la facture");
    }
  };

  const openWhatsApp = (item: Intervention) => {
    const text = encodeURIComponent(
      `Bonjour ${item.client_name},\n\nVotre intervention "${item.title}" a bien été effectuée avec succès par notre équipe.\n\nLe compte-rendu et les photos de réalisation sont disponibles.\nMerci pour votre confiance !`
    );
    const phone = item.client_phone.replace(/[^0-9]/g, "");
    const url = phone ? `https://wa.me/33${phone.replace(/^0/, "")}?text=${text}` : `https://wa.me/?text=${text}`;
    window.open(url, "_blank");
  };

  const filteredItems = interventions.filter((i) => {
    if (filter === "completed") return i.status === "completed";
    if (filter === "scheduled") return i.status !== "completed";
    return true;
  });

  return (
    <div className="min-h-screen bg-slate-100 text-slate-800 pb-20">
      {/* Top Header */}
      <div className="bg-slate-900 text-white px-6 py-6 shadow-md">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="bg-amber-500 text-slate-950 text-xs font-black px-2 py-0.5 rounded uppercase tracking-wider">
                Mode Chantier Pro
              </span>
              <span className="text-slate-400 text-xs font-medium">Temps réel</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-white mt-1">
              Interventions & Suivi Terrain
            </h1>
            <p className="text-sm text-slate-400">
              Photos Avant/Après, PV de réception tactile et facturation sur place.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => setShowNewModal(true)}
              className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white font-semibold text-sm px-4 py-2.5 rounded-lg shadow-md transition"
            >
              <Plus className="w-4 h-4" />
              Planifier Intervention
            </button>
          </div>
        </div>
      </div>

      {/* Main Container */}
      <div className="max-w-6xl mx-auto px-4 mt-6">
        {/* Filters */}
        <div className="flex items-center justify-between mb-4 border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setFilter("all")}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${filter === "all" ? "bg-slate-900 text-white" : "bg-white text-slate-600 hover:bg-slate-200"}`}
            >
              Toutes ({interventions.length})
            </button>
            <button
              onClick={() => setFilter("scheduled")}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${filter === "scheduled" ? "bg-blue-600 text-white" : "bg-white text-slate-600 hover:bg-slate-200"}`}
            >
              À réaliser ({interventions.filter((i) => i.status !== "completed").length})
            </button>
            <button
              onClick={() => setFilter("completed")}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${filter === "completed" ? "bg-emerald-600 text-white" : "bg-white text-slate-600 hover:bg-slate-200"}`}
            >
              Terminées ({interventions.filter((i) => i.status === "completed").length})
            </button>
          </div>
        </div>

        {/* List of Interventions */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredItems.map((inter) => (
            <div
              key={inter.id}
              onClick={() => setActiveIntervention(inter)}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition cursor-pointer flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-blue-600 bg-blue-50 px-2 py-0.5 rounded">
                    {inter.intervention_type}
                  </span>
                  {inter.status === "completed" ? (
                    <span className="flex items-center gap-1 text-xs font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
                      <CheckCircle className="w-3.5 h-3.5" /> Réceptionné
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-xs font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full">
                      <Clock className="w-3.5 h-3.5" /> Planifié
                    </span>
                  )}
                </div>

                <h3 className="font-bold text-slate-900 text-base mb-1">{inter.title}</h3>
                <p className="text-sm font-medium text-slate-700">{inter.client_name}</p>

                <div className="mt-3 space-y-1.5 text-xs text-slate-500">
                  <div className="flex items-center gap-2">
                    <Calendar className="w-3.5 h-3.5 text-slate-400" />
                    <span>{inter.scheduled_date || "Date non fixée"} à {inter.scheduled_time || "09:00"}</span>
                  </div>
                  {inter.address && (
                    <div className="flex items-center gap-2 truncate">
                      <MapPin className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
                      <span className="truncate">{inter.address}</span>
                    </div>
                  )}
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs font-medium">
                <span className="text-slate-400">
                  Photos: {(inter.before_photos?.length || 0) + (inter.after_photos?.length || 0)}
                </span>
                <span className="text-blue-600 flex items-center gap-1 font-semibold">
                  Ouvrir fiche <ChevronRight className="w-3.5 h-3.5" />
                </span>
              </div>
            </div>
          ))}

          {filteredItems.length === 0 && !loading && (
            <div className="col-span-full py-16 text-center bg-white rounded-xl border border-dashed border-slate-300">
              <Calendar className="w-12 h-12 text-slate-300 mx-auto mb-3" />
              <p className="text-slate-600 font-medium">Aucune intervention dans cette catégorie</p>
              <button
                onClick={() => setShowNewModal(true)}
                className="mt-3 text-sm text-blue-600 font-semibold hover:underline"
              >
                + Planifier une première intervention
              </button>
            </div>
          )}
        </div>
      </div>

      {/* DETAIL DRAWER / MODAL */}
      {activeIntervention && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex justify-end">
          <div className="bg-white w-full max-w-2xl h-full shadow-2xl overflow-y-auto flex flex-col animate-in slide-in-from-right duration-200">
            {/* Drawer Header */}
            <div className="bg-slate-900 text-white p-5 flex items-center justify-between sticky top-0 z-10">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-amber-400">
                  {activeIntervention.intervention_type}
                </span>
                <h2 className="text-lg font-bold">{activeIntervention.title}</h2>
              </div>
              <button
                onClick={() => setActiveIntervention(null)}
                className="p-1.5 rounded-full hover:bg-slate-800 text-slate-400 hover:text-white transition"
              >
                <X className="w-6 h-6" />
              </button>
            </div>

            {/* Content */}
            <div className="p-6 space-y-6 flex-1">
              {/* Quick Contact & Navigation Actions */}
              <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                  Client & Itinéraire
                </h3>
                <div className="text-base font-semibold text-slate-800">{activeIntervention.client_name}</div>
                {activeIntervention.address && (
                  <div className="text-sm text-slate-600 mt-1 flex items-center gap-1.5">
                    <MapPin className="w-4 h-4 text-slate-400 flex-shrink-0" />
                    <span>{activeIntervention.address}</span>
                  </div>
                )}

                <div className="flex flex-wrap gap-2 mt-4">
                  {activeIntervention.address && (
                    <a
                      href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(activeIntervention.address)}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1.5 bg-white border border-slate-300 hover:border-blue-500 text-slate-700 px-3 py-1.5 rounded-lg text-xs font-semibold shadow-sm transition"
                    >
                      🗺️ GPS (Google Maps)
                    </a>
                  )}
                  {activeIntervention.client_phone && (
                    <a
                      href={`tel:${activeIntervention.client_phone}`}
                      className="flex items-center gap-1.5 bg-white border border-slate-300 hover:border-emerald-500 text-emerald-700 px-3 py-1.5 rounded-lg text-xs font-semibold shadow-sm transition"
                    >
                      <Phone className="w-3.5 h-3.5" />
                      Appeler ({activeIntervention.client_phone})
                    </a>
                  )}
                  <button
                    onClick={() => openWhatsApp(activeIntervention)}
                    className="flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white px-3 py-1.5 rounded-lg text-xs font-semibold shadow-sm transition"
                  >
                    <Share2 className="w-3.5 h-3.5" />
                    WhatsApp Client
                  </button>
                </div>
              </div>

              {/* DUO PHOTOS AVANT / APRES */}
              <div>
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-bold uppercase tracking-wider text-slate-800 flex items-center gap-2">
                    <Camera className="w-4 h-4 text-blue-600" />
                    Photos du Chantier (Avant / Après)
                  </h3>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {/* Avant */}
                  <div className="border border-slate-200 rounded-xl p-3 bg-slate-50">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-bold text-slate-700 uppercase">1. Avant Travaux</span>
                      <label className="cursor-pointer bg-white border border-slate-300 hover:border-blue-500 text-slate-700 px-2 py-1 rounded text-xs font-semibold shadow-sm">
                        + Ajouter
                        <input
                          type="file"
                          accept="image/*"
                          capture="environment"
                          className="hidden"
                          onChange={(e) => handlePhotoUpload(e, "before")}
                        />
                      </label>
                    </div>

                    <div className="space-y-2">
                      {activeIntervention.before_photos?.map((p, idx) => (
                        <div key={idx} className="relative rounded-lg overflow-hidden border border-slate-200 shadow-sm">
                          <img src={p.url} alt="Avant" className="w-full h-36 object-cover" />
                          <div className="bg-black/50 text-white text-[10px] p-1 absolute bottom-0 left-0 right-0">
                            {p.timestamp}
                          </div>
                        </div>
                      ))}
                      {(!activeIntervention.before_photos || activeIntervention.before_photos.length === 0) && (
                        <div className="h-28 border border-dashed border-slate-300 rounded-lg flex flex-col items-center justify-center text-xs text-slate-400 text-center p-2">
                          <Camera className="w-6 h-6 text-slate-300 mb-1" />
                          Prenez en photo l'état initial
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Après */}
                  <div className="border border-slate-200 rounded-xl p-3 bg-slate-50">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-bold text-slate-700 uppercase">2. Après Réalisation</span>
                      <label className="cursor-pointer bg-white border border-slate-300 hover:border-emerald-500 text-slate-700 px-2 py-1 rounded text-xs font-semibold shadow-sm">
                        + Ajouter
                        <input
                          type="file"
                          accept="image/*"
                          capture="environment"
                          className="hidden"
                          onChange={(e) => handlePhotoUpload(e, "after")}
                        />
                      </label>
                    </div>

                    <div className="space-y-2">
                      {activeIntervention.after_photos?.map((p, idx) => (
                        <div key={idx} className="relative rounded-lg overflow-hidden border border-slate-200 shadow-sm">
                          <img src={p.url} alt="Après" className="w-full h-36 object-cover" />
                          <div className="bg-black/50 text-white text-[10px] p-1 absolute bottom-0 left-0 right-0">
                            {p.timestamp}
                          </div>
                        </div>
                      ))}
                      {(!activeIntervention.after_photos || activeIntervention.after_photos.length === 0) && (
                        <div className="h-28 border border-dashed border-slate-300 rounded-lg flex flex-col items-center justify-center text-xs text-slate-400 text-center p-2">
                          <Camera className="w-6 h-6 text-slate-300 mb-1" />
                          Prenez en photo le résultat fini
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>

              {/* RECEPTION & SIGNATURE */}
              <div>
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-800 mb-2 flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-emerald-600" />
                  PV de Réception & Signature Client
                </h3>

                {activeIntervention.signature_data ? (
                  <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-4">
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2 text-emerald-800 font-bold text-sm">
                        <CheckCircle className="w-5 h-5 text-emerald-600" />
                        Chantier Réceptionné sans réserve
                      </div>
                      <span className="text-xs text-emerald-600">{activeIntervention.signed_at}</span>
                    </div>
                    <p className="text-xs text-emerald-700 mb-3">
                      Signé par : <strong>{activeIntervention.signer_name}</strong>
                    </p>
                    <div className="bg-white p-2 rounded-lg border border-emerald-200 inline-block">
                      <img src={activeIntervention.signature_data} alt="Signature client" className="h-20 object-contain" />
                    </div>

                    <div className="mt-4 pt-3 border-t border-emerald-200">
                      <button
                        onClick={handleConvertToInvoice}
                        className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-2.5 px-4 rounded-lg shadow-sm flex items-center justify-center gap-2 text-sm transition"
                      >
                        <FileText className="w-4 h-4" />
                        Générer la Facture de Solde Immédiate
                      </button>
                    </div>
                  </div>
                ) : (
                  <SignaturePad
                    signerName={signerName || activeIntervention.client_name}
                    onSignerNameChange={setSignerName}
                    onSave={handleSaveSignature}
                  />
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* NEW INTERVENTION MODAL */}
      {showNewModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl animate-in zoom-in-95 duration-150">
            <h2 className="text-lg font-bold text-slate-900 mb-4">Planifier une intervention</h2>
            <form onSubmit={handleCreateIntervention} className="space-y-3">
              <div>
                <label className="text-xs font-semibold text-slate-600">Intitulé / Travaux</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: Remplacement chauffe-eau"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg text-sm mt-1"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-600">Nom du Client</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: Pierre Durand"
                  value={newClient}
                  onChange={(e) => setNewClient(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg text-sm mt-1"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-xs font-semibold text-slate-600">Téléphone</label>
                  <input
                    type="text"
                    placeholder="06 12 34 56 78"
                    value={newPhone}
                    onChange={(e) => setNewPhone(e.target.value)}
                    className="w-full px-3 py-2 border rounded-lg text-sm mt-1"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-600">Type</label>
                  <select
                    value={newType}
                    onChange={(e) => setNewType(e.target.value)}
                    className="w-full px-3 py-2 border rounded-lg text-sm mt-1 bg-white"
                  >
                    <option value="Dépannage">Dépannage</option>
                    <option value="Installation">Installation</option>
                    <option value="Entretien">Entretien</option>
                    <option value="Rénovation">Rénovation</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-600">Adresse de chantier</label>
                <input
                  type="text"
                  placeholder="12 rue de la Paix, 75001 Paris"
                  value={newAddress}
                  onChange={(e) => setNewAddress(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg text-sm mt-1"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-xs font-semibold text-slate-600">Date</label>
                  <input
                    type="date"
                    value={newDate}
                    onChange={(e) => setNewDate(e.target.value)}
                    className="w-full px-3 py-2 border rounded-lg text-sm mt-1"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-600">Heure</label>
                  <input
                    type="time"
                    value={newTime}
                    onChange={(e) => setNewTime(e.target.value)}
                    className="w-full px-3 py-2 border rounded-lg text-sm mt-1"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3">
                <button
                  type="button"
                  onClick={() => setShowNewModal(false)}
                  className="px-4 py-2 border rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-100"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold shadow-sm"
                >
                  Enregistrer l'intervention
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
'''

with open(interventions_page_path, "w", encoding="utf-8") as f:
    f.write(code)

print("Page frontend interventions/page.tsx cree avec succes !")
