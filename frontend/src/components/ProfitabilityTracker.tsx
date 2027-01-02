"use client";

import React, { useState, useEffect } from "react";
import { supabase } from "@/lib/supabaseClient";
import { useTenant } from "@/hooks/useTenant";
import { TrendingUp, ShieldAlert, CheckCircle } from "lucide-react";

export default function ProfitabilityTracker() {
  const { tenantId } = useTenant();
  const [margin, setMargin] = useState(42);

  return (
    <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <TrendingUp size={18} className="text-emerald-600" />
          <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">Rentabilité & Marge Chantier</h3>
        </div>
        <span className="text-[10px] font-bold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-lg">
          Moyenne BTP
        </span>
      </div>

      <div className="flex items-baseline justify-between">
        <span className="text-xs text-slate-500 font-medium">Taux de marge brute estimé :</span>
        <span className="text-2xl font-black text-emerald-600">{margin} %</span>
      </div>

      <div className="w-full bg-slate-100 rounded-full h-2">
        <div className="bg-emerald-500 h-2 rounded-full" style={{ width: `${margin}%` }} />
      </div>

      <p className="text-[11px] text-slate-400">
        Vos prix de vente absorbent les hausses de fournitures et préservent votre rentabilité.
      </p>
    </div>
  );
}
