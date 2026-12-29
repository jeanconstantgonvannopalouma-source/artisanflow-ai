'use client';

import React, { useState } from 'react';
import { createBrowserClient } from '@supabase/ssr';

interface RemindersToggleProps {
  id: string;
  type: 'quotes' | 'invoices';
  initialState?: boolean;
  onStatusChange?: (newState: boolean) => void;
}

export function RemindersToggle({
  id,
  type,
  initialState = true,
  onStatusChange,
}: RemindersToggleProps) {
  const [enabled, setEnabled] = useState(initialState);
  const [loading, setLoading] = useState(false);
  const supabase = createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!
  );

  const handleToggle = async () => {
    setLoading(true);
    const nextState = !enabled;

    try {
      const { error } = await supabase
        .from(type)
        .update({ reminders_enabled: nextState })
        .eq('id', id);

      if (error) {
        throw error;
      }

      setEnabled(nextState);
      if (onStatusChange) {
        onStatusChange(nextState);
      }
    } catch (err: any) {
      alert("Erreur lors de la mise à jour des relances : " + err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="inline-flex items-center justify-between gap-3 px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg shadow-sm">
      <div className="flex items-center gap-2">
        {/* Pastille visuelle d'état */}
        <span
          className={`w-2.5 h-2.5 rounded-full ${
            enabled ? 'bg-emerald-500 animate-pulse' : 'bg-slate-400'
          }`}
        />
        <div className="flex flex-col text-left">
          <span className="text-xs font-semibold text-slate-800">
            Relances {type === 'quotes' ? 'devis' : 'facture'}
          </span>
          <span className="text-[11px] text-slate-500">
            {enabled ? 'Actives (auto)' : 'Désactivées'}
          </span>
        </div>
      </div>

      {/* Bouton switch / action */}
      <button
        type="button"
        onClick={handleToggle}
        disabled={loading}
        title={enabled ? "Désactiver les relances" : "Réactiver les relances"}
        className={`ml-2 px-2.5 py-1 text-xs font-medium rounded-md transition-all duration-200 cursor-pointer ${
          enabled
            ? 'bg-amber-100 text-amber-900 hover:bg-amber-200 border border-amber-300'
            : 'bg-emerald-100 text-emerald-900 hover:bg-emerald-200 border border-emerald-300'
        } ${loading ? 'opacity-50 cursor-not-allowed' : ''}`}>
        {loading ? (
          <span className="flex items-center gap-1">
            <svg className="w-3 h-3 animate-spin" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
            </svg>
            ...
          </span>
        ) : enabled ? (
          '⏸️ Stopper'
        ) : (
          '▶️ Relancer'
        )}
      </button>
    </div>
  );
}