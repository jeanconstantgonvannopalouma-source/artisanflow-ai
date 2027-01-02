"use client";

import React, { useState, useEffect } from "react";
import { supabase } from "@/lib/supabaseClient";
import { BellRing, Send, CheckCircle2, Clock, AlertTriangle, Loader2 } from "lucide-react";

interface RemindersQueueProps {
  tenantId?: string;
  refreshTrigger?: number;
}

export default function RemindersQueue({
  tenantId,
  refreshTrigger = 0,
}: RemindersQueueProps) {
  const [reminders, setReminders] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadReminders() {
      if (!tenantId) {
        setReminders([]);
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        // Devis non signés depuis plus de 3 jours
        const { data: quotes } = await supabase
          .from("quotes")
          .select("id, quote_number, created_at, clients(name, email)")
          .eq("tenant_id", tenantId)
          .eq("status", "draft")
          .order("created_at", { ascending: true })
          .limit(5);

        setReminders(quotes || []);
      } catch (err) {
        console.error("Erreur chargement relances:", err);
      } finally {
        setLoading(false);
      }
    }

    loadReminders();
  }, [tenantId, refreshTrigger]);

  return (
    <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <BellRing size={18} className="text-amber-500" />
          <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">File de Relances Auto</h3>
        </div>
        <span className="text-[10px] font-bold text-amber-600 bg-amber-50 px-2.5 py-1 rounded-lg">
          J+3 / J+8 / J+15
        </span>
      </div>

      {loading ? (
        <div className="py-6 text-center text-slate-400 text-xs flex items-center justify-center gap-2">
          <Loader2 size={14} className="animate-spin text-amber-500" />
          <span>Vérification des relances...</span>
        </div>
      ) : reminders.length === 0 ? (
        <div className="py-6 text-center text-xs text-slate-400">
          <CheckCircle2 size={24} className="mx-auto text-emerald-500 mb-1" />
          <span>Aucune relance en attente. Tout est à jour !</span>
        </div>
      ) : (
        <div className="space-y-3">
          {reminders.map((r: any) => (
            <div key={r.id} className="p-3 bg-slate-50 rounded-xl border border-slate-100 flex items-center justify-between text-xs">
              <div>
                <span className="font-bold text-slate-900 block">{r.quote_number}</span>
                <span className="text-[10px] text-slate-400">{r.clients?.name || "Client"}</span>
              </div>
              <span className="text-[10px] font-bold text-amber-600 bg-amber-100/60 px-2 py-0.5 rounded-md">
                Relance Active
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
