import React, { useState, useEffect } from 'react';
import { Calendar, Clock, MapPin, Phone, CheckCircle2, AlertCircle, Wrench, Navigation, PlusCircle, X, ShieldAlert } from 'lucide-react';
import { api, API_BASE } from '@/services/api';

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
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const handleUpdateStatus = async (id: string, newStatus: string) => {
    try {
      await api.patch(`/interventions/${id}/status?status=${newStatus}`);
      fetchInterventions();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur mise à jour statut:", e);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!clientName || !title) return;
    setSubmitting(true);
    try {
      await api.post(`/interventions/`, {
        tenant_id: TENANT_ID,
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
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur creation intervention:", e);
      alert("Erreur lors de la création de l'intervention. Vérifiez les champs saisis.");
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
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-blue-100 text-blue-700 rounded-lg">
            <Calendar size={22} />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">
              Planning Chantiers & Dépannages du Jour
            </h3>
            <p className="text-xs text-slate-500">
              Navigation GPS 1-clic, appel direct et suivi de l'avancement des interventions
            </p>
          </div>
        </div>

        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-lg transition-all flex items-center justify-center gap-2 shadow-sm"
        >
          <PlusCircle size={15} />
          + Planifier Intervention
        </button>
      </div>

      {/* Liste des Interventions */}
      <div className="p-6">
        {interventions.length === 0 ? (
          <div className="text-center py-8 text-slate-400">
            <CheckCircle2 size={36} className="mx-auto text-slate-300 mb-2" />
            <p className="font-medium text-slate-600">Aucune intervention programmée</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {interventions.map((item) => {
              const isCompleted = item.status === 'completed';
              const isUrgence = item.intervention_type === 'urgence';
              const isChantier = item.intervention_type === 'chantier';
              const mapsUrl = item.address ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(item.address)}` : null;

              return (
                <div
                  key={item.id}
                  className={`p-5 rounded-xl border transition-all ${
                    isCompleted
                      ? 'bg-slate-50/70 border-slate-200 opacity-75'
                      : isUrgence
                        ? 'bg-white border-rose-200 shadow-sm hover:border-rose-400'
                        : 'bg-white border-slate-200 shadow-sm hover:border-blue-400'
                  }`}
                >
                  {/* Badges & Heure */}
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <div className="flex items-center gap-2">
                      <span className="flex items-center gap-1 text-xs font-mono font-bold text-slate-900 bg-slate-100 px-2.5 py-1 rounded-lg">
                        <Clock size={13} className="text-slate-500" />
                        {item.scheduled_time}
                      </span>
                      <span className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${
                        isUrgence 
                          ? 'bg-rose-50 text-rose-700 border border-rose-200' 
                          : isChantier 
                            ? 'bg-blue-50 text-blue-700 border border-blue-200'
                            : 'bg-amber-50 text-amber-700 border border-amber-200'
                      }`}>
                        {isUrgence ? 'Urgence Dépannage' : isChantier ? 'Chantier Rénovation' : 'Entretien Chaudière'}
                      </span>
                    </div>

                    <span className={`text-xs font-bold px-2.5 py-1 rounded-full ${
                      isCompleted ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-slate-100 text-slate-600'
                    }`}>
                      {isCompleted ? 'Terminé' : 'À réaliser'}
                    </span>
                  </div>

                  {/* Titre & Client */}
                  <h4 className="font-bold text-slate-900 text-base mb-1">
                    {item.title}
                  </h4>
                  <div className="text-xs font-semibold text-slate-700 mb-3">
                    Client : <span className="text-blue-600 font-bold">{item.client_name}</span>
                  </div>

                  {/* Coordonnées & GPS */}
                  <div className="space-y-1.5 text-xs text-slate-600 border-t border-slate-100 pt-3 mb-4">
                    {item.address && (
                      <div className="flex items-start gap-2">
                        <MapPin size={14} className="text-slate-400 mt-0.5 flex-shrink-0" />
                        <span className="text-slate-600 line-clamp-1">{item.address}</span>
                      </div>
                    )}
                    {item.notes && (
                      <p className="text-[11px] italic text-slate-500 bg-slate-50 p-2 rounded border border-slate-100">
                        "{item.notes}"
                      </p>
                    )}
                  </div>

                  {/* Boutons d'Action Camionnette */}
                  <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-100">
                    <div className="flex items-center gap-2">
                      {item.client_phone && (
                        <a
                          href={`tel:${item.client_phone}`}
                          className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-colors"
                        >
                          <Phone size={13} className="text-blue-600" />
                          Appeler
                        </a>
                      )}

                      {mapsUrl && (
                        <a
                          href={mapsUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="px-3 py-1.5 bg-blue-50 hover:bg-blue-100 text-blue-700 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-colors border border-blue-200"
                        >
                          <Navigation size={13} />
                          GPS
                        </a>
                      )}
                    </div>

                    <button
                      onClick={() => handleUpdateStatus(item.id, isCompleted ? 'scheduled' : 'completed')}
                      className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
                        isCompleted
                          ? 'bg-slate-200 hover:bg-slate-300 text-slate-700'
                          : 'bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm'
                      }`}
                    >
                      <CheckCircle2 size={14} />
                      {isCompleted ? 'Réactiver' : 'Marquer Terminé'}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Modal Ajout Intervention */}
      {showModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4 z-50 animate-in fade-in duration-200">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-100">
            <div className="flex items-center justify-between mb-4">
              <h4 className="text-lg font-bold text-slate-900">Planifier une Intervention</h4>
              <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-700"><X size={20}/></button>
            </div>

            <form onSubmit={handleCreate} className="space-y-3.5">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Motif de l'intervention</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: Remplacement robinet sous évier"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Type</label>
                  <select
                    value={itype}
                    onChange={(e) => setItype(e.target.value)}
                    className="w-full p-2.5 border border-slate-200 rounded-lg text-sm bg-white outline-none"
                  >
                    <option value="urgence">Urgence Dépannage</option>
                    <option value="chantier">Chantier Rénovation</option>
                    <option value="entretien">Entretien Chaudière</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Heure de RDV</label>
                  <input
                    type="time"
                    value={time}
                    onChange={(e) => setTime(e.target.value)}
                    className="w-full p-2.5 border border-slate-200 rounded-lg text-sm outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Nom du Client</label>
                <input
                  type="text"
                  required
                  placeholder="Ex: Mme Morel"
                  value={clientName}
                  onChange={(e) => setClientName(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Téléphone Client</label>
                <input
                  type="tel"
                  placeholder="Ex: 06 12 34 56 78"
                  value={clientPhone}
                  onChange={(e) => setClientPhone(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Adresse d'intervention (pour GPS)</label>
                <input
                  type="text"
                  placeholder="Ex: 14 Rue de la République, 75011 Paris"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">Consignes / Notes (Optionnel)</label>
                <input
                  type="text"
                  placeholder="Ex: Code porte 1234, clé sous le paillasson"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  className="w-full p-2.5 border border-slate-200 rounded-lg text-sm outline-none"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 text-xs font-bold text-slate-400 hover:text-slate-600"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-xl shadow-md"
                >
                  {submitting ? 'Enregistrement...' : 'Confirmer le RDV'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}