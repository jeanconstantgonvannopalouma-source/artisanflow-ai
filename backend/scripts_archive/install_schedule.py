import os
from sqlalchemy import text
from app.database import engine

print("1. Migration Supabase : Creation de la table 'interventions'...")
try:
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS interventions (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                tenant_id UUID NOT NULL,
                client_id UUID,
                client_name VARCHAR(150) NOT NULL,
                client_phone VARCHAR(50),
                address VARCHAR(255),
                title VARCHAR(200) NOT NULL,
                intervention_type VARCHAR(50) DEFAULT 'depannage',
                scheduled_date DATE DEFAULT CURRENT_DATE,
                scheduled_time VARCHAR(20) DEFAULT '09:00',
                status VARCHAR(50) DEFAULT 'scheduled',
                notes TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """))
        
        # Inserer 2 interventions types si la table est vide pour demontrer la fonctionnalite
        check = conn.execute(text("SELECT COUNT(*) FROM interventions WHERE tenant_id = '1f6bab05-2753-49da-a452-1c4ee6ea9a88'")).scalar()
        if check == 0:
            conn.execute(text("""
                INSERT INTO interventions (tenant_id, client_name, client_phone, address, title, intervention_type, scheduled_time, status, notes)
                VALUES 
                ('1f6bab05-2753-49da-a452-1c4ee6ea9a88', 'Mme Morel', '06 12 34 56 78', '14 Rue de la République, 75011 Paris', 'Dépannage d''urgence : Fuite robinet d''arrêt sous évier', 'urgence', '09:00', 'scheduled', 'Clé d''eau fermée par la cliente'),
                ('1f6bab05-2753-49da-a452-1c4ee6ea9a88', 'Jean Dupont', '06 98 76 54 32', '8 Avenue Victor Hugo, 75016 Paris', 'Pose chauffe-eau thermodynamique 200L', 'chantier', '14:00', 'scheduled', 'Matériel livré par Cedeo le matin');
            """))
    print("OK: Table interventions prete avec donnees de demonstration.")
except Exception as e:
    print(f"Info migration DB: {e}")

# 2. Creation du Router backend/app/routers/interventions.py
router_path = os.path.join("app", "routers", "interventions.py")
router_content = """
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from app.database import get_db

router = APIRouter(prefix="/interventions", tags=["interventions"])

class InterventionCreate(BaseModel):
    tenant_id: str
    client_name: str
    client_phone: Optional[str] = ""
    address: Optional[str] = ""
    title: str
    intervention_type: Optional[str] = "depannage"
    scheduled_time: Optional[str] = "09:00"
    notes: Optional[str] = ""

@router.get("/")
def get_interventions(tenant_id: str, db: Session = Depends(get_db)):
    sql = text(\"\"\"
        SELECT id, client_name, client_phone, address, title, intervention_type, 
               scheduled_time, status, notes, scheduled_date
        FROM interventions 
        WHERE tenant_id::text = :tid 
        ORDER BY status ASC, scheduled_time ASC
    \"\"\")
    res = db.execute(sql, {"tid": tenant_id}).mappings().all()
    return list(res)

@router.post("/")
def create_intervention(payload: InterventionCreate, db: Session = Depends(get_db)):
    sql = text(\"\"\"
        INSERT INTO interventions (tenant_id, client_name, client_phone, address, title, intervention_type, scheduled_time, notes, status)
        VALUES (:tid, :cn, :cp, :addr, :title, :itype, :stime, :notes, 'scheduled')
        RETURNING id
    \"\"\")
    res = db.execute(sql, {
        "tid": payload.tenant_id,
        "cn": payload.client_name,
        "cp": payload.client_phone,
        "addr": payload.address,
        "title": payload.title,
        "itype": payload.intervention_type,
        "stime": payload.scheduled_time,
        "notes": payload.notes
    }).fetchone()
    db.commit()
    return {"status": "success", "id": str(res[0])}

@router.patch("/{intervention_id}/status")
def update_status(intervention_id: str, status: str, db: Session = Depends(get_db)):
    sql = text(\"\"\"
        UPDATE interventions 
        SET status = :st 
        WHERE id::text = :id
        RETURNING id
    \"\"\")
    res = db.execute(sql, {"st": status, "id": intervention_id}).fetchone()
    db.commit()
    if not res:
        raise HTTPException(status_code=404, detail="Intervention non trouvée")
    return {"status": "success"}
"""

with open(router_path, "w", encoding="utf-8") as f:
    f.write(router_content.strip())
print(f"OK: Router interventions cree : {router_path}")

# 3. Enregistrement dans app/main.py
main_path = os.path.join("app", "main.py")
if os.path.exists(main_path):
    with open(main_path, "r", encoding="utf-8") as f:
        main_code = f.read()
    if "interventions.router" not in main_code:
        main_code = "from app.routers import interventions\n" + main_code
        main_code = main_code.replace("app.include_router(profitability.router", "app.include_router(interventions.router, prefix=\"/api/v1\")\napp.include_router(profitability.router")
        with open(main_path, "w", encoding="utf-8") as f:
            f.write(main_code)
        print("OK: Router interventions enregistre dans main.py")

# 4. Creation du Composant React InterventionsSchedule.tsx
current_dir = os.getcwd()
if os.path.basename(current_dir) == "backend":
    frontend_dir = os.path.join("..", "frontend")
else:
    frontend_dir = "frontend"

comp_path = os.path.join(frontend_dir, "src", "components", "InterventionsSchedule.tsx")
page_path = os.path.join(frontend_dir, "src", "app", "page.tsx")

comp_content = """
import React, { useState, useEffect } from 'react';
import { Calendar, Clock, MapPin, Phone, CheckCircle2, AlertCircle, Wrench, Navigation, PlusCircle, X, ShieldAlert } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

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
      const res = await axios.get(`${API_BASE}/interventions/?tenant_id=${TENANT_ID}`);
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
      await axios.patch(`${API_BASE}/interventions/${id}/status?status=${newStatus}`);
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
      await axios.post(`${API_BASE}/interventions/`, {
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
"""

with open(comp_path, "w", encoding="utf-8") as f:
    f.write(comp_content.strip())
print(f"OK: Composant cree : {comp_path}")

# 5. Insertion dans page.tsx (juste apres MetricCards)
if os.path.exists(page_path):
    with open(page_path, "r", encoding="utf-8") as f:
        page_code = f.read()

    if "InterventionsSchedule" not in page_code:
        if "import MetricCards" in page_code:
            page_code = page_code.replace("import MetricCards", "import InterventionsSchedule from '@/components/InterventionsSchedule';\nimport MetricCards")
        else:
            page_code = "import InterventionsSchedule from '@/components/InterventionsSchedule';\n" + page_code

        if "<MetricCards />" in page_code:
            page_code = page_code.replace("<MetricCards />", "<MetricCards />\n\n          {/* Planning Chantiers & Depannages */}\n          <InterventionsSchedule />")

        with open(page_path, "w", encoding="utf-8") as f:
            f.write(page_code)
        print(f"OK: InterventionsSchedule integre dans {page_path}")
