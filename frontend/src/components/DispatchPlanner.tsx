"use client";

import React, { useState, useEffect, useRef } from "react";
import {
  Calendar, Clock, MapPin, Phone, MessageSquare, Navigation,
  CheckCircle2, AlertCircle, PlusCircle, X, Wrench, FileText,
  Receipt, PenTool, Flame, ShieldCheck, ArrowRight, RotateCcw
} from "lucide-react";
import { api } from "@/services/api";

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface Intervention {
  id: string;
  client_id?: string;
  client_name: string;
  client_phone?: string;
  address?: string;
  title: string;
  intervention_type: string;
  scheduled_date?: string;
  scheduled_time: string;
  status: string;
  notes?: string;
  quote_id?: string;
  invoice_id?: string;
  total_ttc?: number;
  signature_data?: string;
  signer_name?: string;
  signed_at?: string;
}

export default function DispatchPlanner({ onRefreshNeeded }: { onRefreshNeeded?: () => void }) {
  const [interventions, setInterventions] = useState<Intervention[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterPeriod, setFilterPeriod] = useState<"today" | "all" | "urgence" | "completed">("today");

  // Modal Création
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    title: "",
    client_name: "",
    client_phone: "",
    address: "",
    intervention_type: "depannage",
    scheduled_date: new Date().toISOString().split("T")[0],
    scheduled_time: "09:00",
    notes: ""
  });

  // Modal Signature PV
  const [signingItem, setSigningItem] = useState<Intervention | null>(null);
  const [signerName, setSignerName] = useState("");
  const [signing, setSigning] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isDrawing, setIsDrawing] = useState(false);

  // Conversion Facture
  const [convertingId, setConvertingId] = useState<string | null>(null);

  const fetchInterventions = async () => {
    try {
      setLoading(true);
      const res = await api.get(`/interventions/?tenant_id=${TENANT_ID}`);
      setInterventions(Array.isArray(res.data) ? res.data : []);
    } catch (e) {
      console.error("Erreur chargement interventions:", e);
      setInterventions([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInterventions();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title.trim() || !form.client_name.trim()) return;

    try {
      setCreating(true);
      await api.post(`/interventions/?tenant_id=${TENANT_ID}`, form);
      setShowCreateModal(false);
      setForm({
        title: "",
        client_name: "",
        client_phone: "",
        address: "",
        intervention_type: "depannage",
        scheduled_date: new Date().toISOString().split("T")[0],
        scheduled_time: "09:00",
        notes: ""
      });
      fetchInterventions();
      if (onRefreshNeeded) onRefreshNeeded();
    } catch (e: any) {
      console.error("Erreur création intervention:", e);
      const msg = e?.response?.data?.detail || "Erreur lors de la création de l'intervention";
      alert(typeof msg === "string" ? msg : JSON.stringify(msg));
    } finally {
      setCreating(false);
    }
  };

  const handleUpdateStatus = async (id: string, newStatus: string) => {
    try {
      await api.patch(`/interventions/${id}/status?status=${newStatus}&tenant_id=${TENANT_ID}`);
      fetchInterventions();
      if (onRefreshNeeded) onRefreshNeeded();
    } catch (e) {
      console.error("Erreur maj statut:", e);
    }
  };

  const handleConvertToInvoice = async (interventionId: string) => {
    try {
      setConvertingId(interventionId);
      const res = await api.post(`/interventions/${interventionId}/convert-to-final-invoice?tenant_id=${TENANT_ID}`);
      alert(res.data.message || "Facture générée avec succès !");
      fetchInterventions();
      if (onRefreshNeeded) onRefreshNeeded();
    } catch (e: any) {
      console.error("Erreur conversion facture:", e);
      const msg = e?.response?.data?.detail || "Erreur lors de la conversion en facture";
      alert(typeof msg === "string" ? msg : JSON.stringify(msg));
    } finally {
      setConvertingId(null);
    }
  };

  // Canvas Signature
  const startDrawing = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    setIsDrawing(true);
    const rect = canvas.getBoundingClientRect();
    const x = "touches" in e ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = "touches" in e ? e.touches[0].clientY - rect.top : e.clientY - rect.top;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineWidth = 2.5;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#1e293b";
  };

  const draw = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    const x = "touches" in e ? e.touches[0].clientX - rect.left : e.clientX - rect.left;
    const y = "touches" in e ? e.touches[0].clientY - rect.top : e.clientY - rect.top;
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const stopDrawing = () => {
    setIsDrawing(false);
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
  };

  const handleSaveSignature = async () => {
    if (!signingItem || !canvasRef.current || !signerName.trim()) {
      alert("Veuillez renseigner le nom du signataire et apposer une signature.");
      return;
    }
    try {
      setSigning(true);
      const signatureData = canvasRef.current.toDataURL("image/png");
      await api.post(`/interventions/${signingItem.id}/sign?tenant_id=${TENANT_ID}`, {
        signature_data: signatureData,
        signer_name: signerName
      });
      setSigningItem(null);
      setSignerName("");
      fetchInterventions();
      if (onRefreshNeeded) onRefreshNeeded();
    } catch (e: any) {
      console.error("Erreur signature:", e);
      const msg = e?.response?.data?.detail || "Erreur lors de l'enregistrement de la signature";
      alert(typeof msg === "string" ? msg : JSON.stringify(msg));
    } finally {
      setSigning(false);
    }
  };

  const todayStr = new Date().toISOString().split("T")[0];

  const filteredInterventions = interventions.filter(it => {
    if (filterPeriod === "today") return it.scheduled_date === todayStr;
    if (filterPeriod === "urgence") return it.intervention_type?.toLowerCase() === "urgence" || it.intervention_type?.toLowerCase() === "depannage";
    if (filterPeriod === "completed") return it.status === "completed";
    return true;
  });

  const countToday = interventions.filter(it => it.scheduled_date === todayStr).length;
  const countUrgence = interventions.filter(it => it.intervention_type?.toLowerCase() === "urgence" || it.intervention_type?.toLowerCase() === "depannage").length;

  return (
    <div className="space-y-6">
      {/* Top Banner KPI Planning */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center font-bold">
            <Calendar size={24} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Aujourd'hui</div>
            <div className="text-2xl font-black text-slate-900">{countToday} intervention(s)</div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center font-bold">
            <Flame size={24} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Urgences & Dépannages</div>
            <div className="text-2xl font-black text-rose-600">{countUrgence}</div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center font-bold">
            <ShieldCheck size={24} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Interventions Réalisées</div>
            <div className="text-2xl font-black text-emerald-700">
              {interventions.filter(it => it.status === "completed").length}
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs flex items-center justify-between">
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Planning Chantier</div>
            <div className="text-sm font-bold text-slate-800 mt-0.5">Nouveau RDV</div>
          </div>
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-bold px-4 py-2.5 rounded-xl shadow-md transition-all text-xs"
          >
            <PlusCircle size={16} />
            + Planifier RDV
          </button>
        </div>
      </div>

      {/* Liste & Cartes Tournée */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-100">
          <div>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
              <Calendar size={22} className="text-blue-600" />
              Tournée des Chantiers & Dépannages
            </h2>
            <p className="text-xs text-slate-500 mt-1">
              Accès GPS direct, signature de fin de chantier sur écran et facturation immédiate en 1 clic.
            </p>
          </div>

          {/* Filtres Période */}
          <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-semibold">
            <button
              onClick={() => setFilterPeriod("today")}
              className={`px-3.5 py-1.5 rounded-lg transition ${filterPeriod === "today" ? "bg-white shadow-xs text-blue-700 font-bold" : "text-slate-600 hover:text-slate-900"}`}
            >
              Aujourd'hui ({countToday})
            </button>
            <button
              onClick={() => setFilterPeriod("all")}
              className={`px-3.5 py-1.5 rounded-lg transition ${filterPeriod === "all" ? "bg-white shadow-xs text-blue-700 font-bold" : "text-slate-600 hover:text-slate-900"}`}
            >
              Tous ({interventions.length})
            </button>
            <button
              onClick={() => setFilterPeriod("urgence")}
              className={`px-3.5 py-1.5 rounded-lg transition ${filterPeriod === "urgence" ? "bg-rose-50 text-rose-700 font-bold" : "text-slate-600 hover:text-slate-900"}`}
            >
              Dépannages
            </button>
            <button
              onClick={() => setFilterPeriod("completed")}
              className={`px-3.5 py-1.5 rounded-lg transition ${filterPeriod === "completed" ? "bg-emerald-50 text-emerald-700 font-bold" : "text-slate-600 hover:text-slate-900"}`}
            >
              Terminés
            </button>
          </div>
        </div>

        {/* Grille Interventions */}
        {loading ? (
          <div className="py-16 text-center text-slate-400 text-sm">Chargement du planning...</div>
        ) : filteredInterventions.length === 0 ? (
          <div className="py-16 text-center text-slate-400">
            <CheckCircle2 size={40} className="mx-auto text-slate-300 mb-3" />
            <p className="font-bold text-slate-700 text-sm">Aucune intervention dans cette vue</p>
            <p className="text-xs text-slate-400 mt-1">Cliquez sur "+ Planifier RDV" pour ajouter un chantier à votre tournée.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 pt-6">
            {filteredInterventions.map((it) => {
              const isCompleted = it.status === "completed";
              const isUrgence = it.intervention_type?.toLowerCase() === "urgence" || it.intervention_type?.toLowerCase() === "depannage";
              const isChantier = it.intervention_type?.toLowerCase() === "chantier" || it.intervention_type?.toLowerCase() === "installation";
              const mapsUrl = it.address ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(it.address)}` : null;
              const phoneClean = (it.client_phone || "").replace(/[^0-9+]/g, "");
              const whatsappUrl = phoneClean ? `https://wa.me/${phoneClean.startsWith("0") ? "33" + phoneClean.slice(1) : phoneClean}` : null;

              return (
                <div
                  key={it.id}
                  className={`rounded-2xl border p-5 flex flex-col justify-between transition-all ${
                    isCompleted
                      ? "bg-slate-50/70 border-slate-200 opacity-80"
                      : isUrgence
                        ? "bg-white border-rose-300 shadow-md hover:border-rose-500"
                        : "bg-white border-slate-200 shadow-xs hover:border-blue-400 hover:shadow-md"
                  }`}
                >
                  <div>
                    {/* Header Carte Intervention */}
                    <div className="flex items-start justify-between gap-2 mb-3">
                      <div className="flex items-center gap-2">
                        <span className="flex items-center gap-1.5 text-xs font-mono font-bold text-slate-900 bg-slate-100 px-3 py-1 rounded-lg">
                          <Clock size={13} className="text-slate-500" />
                          {it.scheduled_time || "09:00"}
                        </span>
                        <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
                          isUrgence
                            ? "bg-rose-100 text-rose-800 border border-rose-200"
                            : isChantier
                              ? "bg-blue-100 text-blue-800 border border-blue-200"
                              : "bg-amber-100 text-amber-800 border border-amber-200"
                        }`}>
                          {isUrgence ? "⚡ Urgence Dépannage" : isChantier ? "🏗️ Chantier Rénov." : "🔧 Entretien / Révision"}
                        </span>
                      </div>
                      <span className={`text-xs font-bold px-2.5 py-1 rounded-full ${
                        isCompleted ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-700"
                      }`}>
                        {isCompleted ? "✓ Réalisé" : "À faire"}
                      </span>
                    </div>

                    {/* Titre & Client */}
                    <h3 className="font-bold text-slate-900 text-base mb-1">
                      {it.title}
                    </h3>
                    <div className="text-xs text-slate-700 mb-3">
                      Client : <span className="font-bold text-blue-700">{it.client_name}</span>
                      {it.scheduled_date && (
                        <span className="text-slate-400 ml-2 font-mono">({it.scheduled_date})</span>
                      )}
                    </div>

                    {/* Coordonnées & GPS */}
                    <div className="space-y-2 py-3 border-y border-slate-100 text-xs text-slate-600">
                      {it.address && (
                        <div className="flex items-start gap-2">
                          <MapPin size={14} className="text-slate-400 mt-0.5 flex-shrink-0" />
                          <span className="text-slate-700 font-medium">{it.address}</span>
                        </div>
                      )}
                      {it.notes && (
                        <p className="text-[11px] italic text-slate-600 bg-amber-50/70 p-2.5 rounded-xl border border-amber-200/60">
                          📌 "{it.notes}"
                        </p>
                      )}
                      {it.signed_at && (
                        <div className="flex items-center gap-2 text-emerald-700 text-[11px] font-semibold bg-emerald-50 p-2 rounded-xl border border-emerald-200/60">
                          <ShieldCheck size={14} />
                          Signé par {it.signer_name} le {it.signed_at}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Actions Camionnette & Clôture */}
                  <div className="pt-4 flex flex-wrap items-center justify-between gap-2">
                    {/* Boutons Mobile */}
                    <div className="flex items-center gap-2">
                      {it.client_phone && (
                        <a
                          href={`tel:${it.client_phone}`}
                          title="Appeler"
                          className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-xl text-xs font-bold flex items-center gap-1.5 transition"
                        >
                          <Phone size={13} className="text-blue-600" />
                          Appel
                        </a>
                      )}
                      {whatsappUrl && (
                        <a
                          href={whatsappUrl}
                          target="_blank"
                          rel="noreferrer"
                          title="WhatsApp"
                          className="px-3 py-1.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 rounded-xl text-xs font-bold flex items-center gap-1.5 transition border border-emerald-200/60"
                        >
                          <MessageSquare size={13} />
                          WhatsApp
                        </a>
                      )}
                      {mapsUrl && (
                        <a
                          href={mapsUrl}
                          target="_blank"
                          rel="noreferrer"
                          title="Navigation GPS"
                          className="px-3 py-1.5 bg-blue-50 hover:bg-blue-100 text-blue-700 rounded-xl text-xs font-bold flex items-center gap-1.5 transition border border-blue-200/60"
                        >
                          <Navigation size={13} />
                          GPS
                        </a>
                      )}
                    </div>

                    {/* Actions Métier (Signature / Facturation) */}
                    <div className="flex items-center gap-2">
                      {!it.signature_data && !isCompleted && (
                        <button
                          onClick={() => {
                            setSigningItem(it);
                            setSignerName(it.client_name);
                          }}
                          className="px-3 py-1.5 bg-slate-800 hover:bg-black text-white rounded-xl text-xs font-bold flex items-center gap-1.5 shadow-xs transition"
                        >
                          <PenTool size={13} />
                          Faire Signer
                        </button>
                      )}
                      {!it.invoice_id ? (
                        <button
                          onClick={() => handleConvertToInvoice(it.id)}
                          disabled={convertingId === it.id}
                          className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold flex items-center gap-1.5 shadow-xs transition"
                        >
                          <Receipt size={13} />
                          {convertingId === it.id ? "Facturation..." : "Facturer 1-Clic"}
                        </button>
                      ) : (
                        <span className="px-3 py-1.5 bg-emerald-50 text-emerald-700 rounded-xl text-xs font-bold flex items-center gap-1 border border-emerald-200">
                          <CheckCircle2 size={13} />
                          Facturé
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* MODAL PLANIFICATION NOUVELLE INTERVENTION */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-in fade-in duration-150">
          <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl border border-slate-100">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-black text-slate-900 flex items-center gap-2">
                <Calendar size={20} className="text-blue-600" />
                Planifier un RDV Chantier
              </h3>
              <button onClick={() => setShowCreateModal(false)} className="text-slate-400 hover:text-slate-700">
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleCreate} className="space-y-3.5">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Motif du Chantier / Travaux *</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: Remplacement tableau électrique + chauffe-eau"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Date</label>
                  <input
                    type="date"
                    value={form.scheduled_date}
                    onChange={(e) => setForm({ ...form, scheduled_date: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Heure de RDV</label>
                  <input
                    type="time"
                    value={form.scheduled_time}
                    onChange={(e) => setForm({ ...form, scheduled_time: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Type d'intervention</label>
                  <select
                    value={form.intervention_type}
                    onChange={(e) => setForm({ ...form, intervention_type: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium bg-white focus:outline-none"
                  >
                    <option value="depannage">⚡ Dépannage Urgence</option>
                    <option value="chantier">🏗️ Chantier Rénov.</option>
                    <option value="entretien">🔧 Entretien / Révision</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Téléphone Client</label>
                  <input
                    type="tel"
                    placeholder="06 12 34 56 78"
                    value={form.client_phone}
                    onChange={(e) => setForm({ ...form, client_phone: e.target.value })}
                    className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Nom du Client *</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: M. Robert Durand"
                  value={form.client_name}
                  onChange={(e) => setForm({ ...form, client_name: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Adresse Chantier (pour GPS)</label>
                <input
                  type="text"
                  placeholder="Ex: 14 Rue des Lilas, 75020 Paris"
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Consignes & Digicodes (Optionnel)</label>
                <input
                  type="text"
                  placeholder="Ex: Code porte A452, disjoncteur au sous-sol"
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none"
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
                  {creating ? "Planification..." : "Confirmer le RDV"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL SIGNATURE PV TACTILE */}
      {signingItem && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-in fade-in duration-150">
          <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl border border-slate-100">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-black text-slate-900 flex items-center gap-2">
                <PenTool size={20} className="text-blue-600" />
                Signature PV de Réception
              </h3>
              <button onClick={() => setSigningItem(null)} className="text-slate-400 hover:text-slate-700">
                <X size={20} />
              </button>
            </div>
            <p className="text-xs text-slate-500 mb-3">
              Faites signer le client pour attester de la bonne réalisation des travaux pour <strong className="text-slate-800">{signingItem.title}</strong>.
            </p>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Nom du signataire</label>
                <input
                  type="text"
                  value={signerName}
                  onChange={(e) => setSignerName(e.target.value)}
                  placeholder="Ex: M. Jean Dupont"
                  className="w-full p-2.5 border border-slate-200 rounded-xl text-xs font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="block text-xs font-bold text-slate-700 uppercase">Signature tactile</label>
                  <button
                    type="button"
                    onClick={clearCanvas}
                    className="text-[11px] font-bold text-slate-400 hover:text-slate-700 flex items-center gap-1"
                  >
                    <RotateCcw size={12} />
                    Effacer
                  </button>
                </div>
                <div className="border-2 border-dashed border-slate-300 rounded-2xl bg-slate-50/50 p-1">
                  <canvas
                    ref={canvasRef}
                    width={360}
                    height={160}
                    onMouseDown={startDrawing}
                    onMouseMove={draw}
                    onMouseUp={stopDrawing}
                    onMouseLeave={stopDrawing}
                    onTouchStart={startDrawing}
                    onTouchMove={draw}
                    onTouchEnd={stopDrawing}
                    className="w-full h-40 bg-white rounded-xl touch-none cursor-crosshair"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setSigningItem(null)}
                  className="px-4 py-2 text-xs font-bold text-slate-400 hover:text-slate-600"
                >
                  Annuler
                </button>
                <button
                  type="button"
                  onClick={handleSaveSignature}
                  disabled={signing}
                  className="px-5 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl shadow-md transition flex items-center gap-1.5"
                >
                  <CheckCircle2 size={15} />
                  {signing ? "Enregistrement..." : "Valider & Clôturer"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
