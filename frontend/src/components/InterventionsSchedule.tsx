import React, { useState, useEffect } from "react";
import { Calendar, Clock, MapPin, Phone, CheckCircle2, AlertCircle, Wrench, Navigation, PlusCircle, X, ShieldAlert } from "lucide-react";
import { api } from "@/services/api";

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface Intervention {
  id: string;
  client_name: string;
  client_phone?: string;
  address?: string;
  title: string;
  intervention_type: string;
  scheduled_time: string;
  status: string;
  notes?: string;
}

export default function InterventionsSchedule() {
  const [interventions, setInterventions] = useState<Intervention[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Form
  const [clientName, setClientName] = useState("");
  const [clientPhone, setClientPhone] = useState("");
  const [address, setAddress] = useState("");
  const [title, setTitle] = useState("");
  const [itype, setItype] = useState("depannage");
  const [time, setTime] = useState("09:00");
  const [notes, setNotes] = useState("");

  const fetchInterventions = async () => {
    try {
      const res = await api.get(`/interventions/?tenant_id=${TENANT_ID}`);
      setInterventions(Array.isArray(res.data) ? res.data : []);
    } catch (e) {
      console.error("Erreur chargement interventions:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInterventions();
    const handleRefresh = () => fetchInterventions();
    window.addEventListener("refreshDashboard", handleRefresh);
    return () => window.removeEventListener("refreshDashboard", handleRefresh);
  }, []);

  const handleUpdateStatus = async (id: string, newStatus: string) => {
    try {
      await api.patch(`/interventions/${id}/status?status=${newStatus}&tenant_id=${TENANT_ID}`);
      fetchInterventions();
      window.dispatchEvent(new Event("refreshDashboard"));
    } catch (e) {
      console.error("Erreur mise à jour statut:", e);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!clientName.trim() || !title.trim()) return;
    setSubmitting(true);
    try {
      await api.post(`/interventions/?tenant_id=${TENANT_ID}`, {
        client_name: clientName,
        client_phone: clientPhone,
        address: address,
        title: title,
        intervention_type: itype,
        scheduled_time: time,
        notes: notes
      });
      setShowModal(false);
      setClientName("");
      setClientPhone("");
      setAddress("");
      setTitle("");
      setNotes("");
      fetchInterventions();
      window.dispatchEvent(new Event("refreshDashboard"));
    } catch (e: any) {
      console.error("Erreur creation intervention:", e);
      const msg = e?.response?.data?.detail || "Erreur lors de la création de l'intervention. Vérifiez les champs saisis.";
      alert(typeof msg === "string" ? msg : JSON.stringify(msg));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse mt-8 h-48"></div>;
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden mt-8">
      {/* Header */}
      <div className="p-6 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-slate-50/50">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-bold text-slate-900">Planning & Chantiers du Jour</h2>
            <span className="bg-blue-100 text-blue-800 text-xs px-2.5 py-0.5 rounded-full font-semibold">
              {interventions.filter(i => i.status !== "completed").length} en attente
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Navigation GPS 1-clic, appel direct et suivi de l'avancement des interventions
          </p>
        </div>

        <button
          onClick={() => setShowModal(true)}
          className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-sm transition"
        >
          <PlusCircle size={16} />
          Nouvelle Intervention
        </button>
      </div>

      {/* Liste des Interventions */}
      {interventions.length === 0 ? (
        <div className="p-8 text-center text-slate-400">
          <Calendar size={36} className="mx-auto text-slate-300 mb-2" />
          <p className="font-medium text-slate-600">Aucune intervention planifiée pour le moment</p>
          <p className="text-xs text-slate-400 mt-1">Cliquez sur "Nouvelle Intervention" pour ajouter un chantier à la tournée.</p>
        </div>
      ) : (
        <div className="divide-y divide-slate-100">
          {interventions.map((item) => {
            const isCompleted = item.status === "completed";
            const isUrgence = item.intervention_type === "urgence" || item.intervention_type === "depannage";
            const mapsUrl = item.address ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(item.address)}` : null;

            return (
              <div
                key={item.id}
                className={`p-5 flex flex-col md:flex-row md:items-center justify-between gap-4 transition hover:bg-slate-50/80 ${
                  isCompleted ? "opacity-60 bg-slate-50/40" : ""
                }`}
              >
                <div className="flex items-start gap-4">
                  <div className={`p-3 rounded-xl flex flex-col items-center justify-center min-w-[64px] font-mono ${
                    isCompleted ? "bg-slate-100 text-slate-500" : isUrgence ? "bg-rose-50 text-rose-700 font-bold border border-rose-200" : "bg-blue-50 text-blue-700 font-bold"
                  }`}>
                    <Clock size={16} className="mb-0.5" />
                    <span className="text-xs">{item.scheduled_time || "09:00"}</span>
                  </div>

                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <h4 className={`font-bold text-sm ${isCompleted ? "line-through text-slate-500" : "text-slate-900"}`}>
                        {item.title}
                      </h4>
                      <span className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase ${
                        isUrgence ? "bg-rose-100 text-rose-800" : "bg-slate-100 text-slate-700"
                      }`}>
                        {item.intervention_type}
                      </span>
                    </div>

                    <p className="text-xs text-slate-600 font-medium mt-0.5">
                      Client : <span className="text-blue-600 font-semibold">{item.client_name}</span>
                    </p>

                    {item.address && (
                      <p className="text-xs text-slate-500 flex items-center gap-1 mt-1">
                        <MapPin size={12} className="text-slate-400" />
                        {item.address}
                      </p>
                    )}

                    {item.notes && (
                      <p className="text-xs italic text-slate-400 mt-1 bg-amber-50 p-1.5 rounded border border-amber-100 inline-block">
                        Note : {item.notes}
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 self-end md:self-center">
                  {item.client_phone && (
                    <a
                      href={`tel:${item.client_phone}`}
                      className="p-2 text-slate-600 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition"
                      title="Appeler le client"
                    >
                      <Phone size={18} />
                    </a>
                  )}

                  {mapsUrl && (
                    <a
                      href={mapsUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="p-2 text-slate-600 hover:text-emerald-600 hover:bg-emerald-50 rounded-lg transition"
                      title="Ouvrir GPS (Google Maps)"
                    >
                      <Navigation size={18} />
                    </a>
                  )}

                  {!isCompleted ? (
                    <button
                      onClick={() => handleUpdateStatus(item.id, "completed")}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 rounded-lg text-xs font-semibold transition"
                    >
                      <CheckCircle2 size={14} />
                      Terminer
                    </button>
                  ) : (
                    <button
                      onClick={() => handleUpdateStatus(item.id, "scheduled")}
                      className="text-xs text-slate-400 hover:text-slate-600 underline"
                    >
                      Rouvrir
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* MODAL AJOUT */}
      {showModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-slate-100">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-slate-900 text-base flex items-center gap-2">
                <Wrench size={18} className="text-blue-600" />
                Planifier une intervention
              </h3>
              <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-600">
                <X size={18} />
              </button>
            </div>

            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Titre / Objet des travaux *</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: Remplacement chauffe-eau"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Nom du Client *</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: M. Robert Durand"
                  value={clientName}
                  onChange={(e) => setClientName(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Téléphone</label>
                  <input
                    type="tel"
                    placeholder="06 12 34 56 78"
                    value={clientPhone}
                    onChange={(e) => setClientPhone(e.target.value)}
                    className="w-full p-2.5 border border-slate-200 rounded-lg text-xs focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Heure de RDV</label>
                  <input
                    type="time"
                    value={time}
                    onChange={(e) => setTime(e.target.value)}
                    className="w-full p-2.5 border border-slate-200 rounded-lg text-xs focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Type d'intervention</label>
                <select
                  value={itype}
                  onChange={(e) => setItype(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-xs bg-white focus:outline-none"
                >
                  <option value="depannage">Dépannage / Urgence</option>
                  <option value="chantier">Chantier / Rénovation</option>
                  <option value="entretien">Entretien / Visite annuelle</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Adresse</label>
                <input
                  type="text"
                  placeholder="14 Rue des Lilas, 75020 Paris"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-xs focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Notes / Digicodes</label>
                <input
                  type="text"
                  placeholder="Code A452, disjoncteur au sous-sol"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-xs focus:outline-none"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-3 py-2 text-xs font-semibold text-slate-500 hover:text-slate-700"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold transition"
                >
                  {submitting ? "Création..." : "Enregistrer"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
