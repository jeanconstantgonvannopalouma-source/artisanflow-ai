"use client";

import React, { useState, useEffect } from "react";
import { supabase } from "@/lib/supabaseClient";
import { useTenant } from "@/hooks/useTenant";
import { Calendar, Plus, Clock, MapPin, User, CheckCircle2, Loader2 } from "lucide-react";

export default function DispatchPlanner({ onRefreshNeeded }: { onRefreshNeeded?: () => void }) {
  const { tenantId } = useTenant();
  const [interventions, setInterventions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadInterventions() {
      if (!tenantId) return;
      try {
        setLoading(true);
        const { data } = await supabase
          .from("interventions")
          .select("*, clients(name, address)")
          .eq("tenant_id", tenantId)
          .order("scheduled_date", { ascending: true });

        setInterventions(data || []);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }

    loadInterventions();
  }, [tenantId]);

  return (
    <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-black text-slate-900 flex items-center gap-2">
            <Calendar size={20} className="text-blue-600" />
            <span>Planning des Interventions Chantiers</span>
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Visualisez vos rendez-vous, travaux programmés et passages d'équipes.
          </p>
        </div>
      </div>

      {loading ? (
        <div className="py-12 text-center text-xs text-slate-400 flex items-center justify-center gap-2">
          <Loader2 size={16} className="animate-spin text-blue-600" />
          <span>Chargement du planning...</span>
        </div>
      ) : interventions.length === 0 ? (
        <div className="py-12 text-center border-2 border-dashed border-slate-200 rounded-2xl">
          <Calendar size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-xs font-semibold text-slate-600">Aucune intervention programmée</p>
          <p className="text-[11px] text-slate-400 mt-1">Les rendez-vous validés avec vos clients s'afficheront ici.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {interventions.map((it) => (
            <div key={it.id} className="p-4 bg-slate-50 rounded-2xl border border-slate-200 space-y-2">
              <span className="font-bold text-xs text-slate-900 block">{it.title}</span>
              <div className="text-[11px] text-slate-500 flex items-center gap-1.5">
                <MapPin size={12} className="text-slate-400" />
                <span>{it.clients?.address || "Adresse chantier"}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
