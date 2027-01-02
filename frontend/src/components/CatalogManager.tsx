"use client";

import React, { useState, useEffect } from "react";
import { supabase } from "@/lib/supabaseClient";
import { useTenant } from "@/hooks/useTenant";
import { Layers, Plus, Trash2, Search, Loader2 } from "lucide-react";

export default function CatalogManager() {
  const { tenantId, loading: tenantLoading } = useTenant();
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAdd, setShowAdd] = useState(false);
  const [title, setTitle] = useState("");
  const [unit, setUnit] = useState("u");
  const [price, setPrice] = useState(100);

  const fetchItems = async () => {
    if (!tenantId) {
      if (!tenantLoading) setLoading(false);
      return;
    }
    try {
      setLoading(true);
      const { data, error } = await supabase
        .from("catalog_items")
        .select("*")
        .eq("tenant_id", tenantId)
        .order("title");
      if (error) throw error;
      setItems(data || []);
    } catch (e) {
      console.error("Erreur catalogue:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchItems();
  }, [tenantId, tenantLoading]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tenantId || !title.trim()) return;

    try {
      await supabase.from("catalog_items").insert({
        tenant_id: tenantId,
        title: title.trim(),
        unit: unit,
        unit_price_ht: price,
      });
      setTitle("");
      setShowAdd(false);
      fetchItems();
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <Layers size={18} className="text-blue-600" />
          <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">Catalogue Ouvrages & Matériaux</h3>
        </div>
        <button
          onClick={() => setShowAdd(!showAdd)}
          className="text-xs font-bold text-blue-600 hover:text-blue-700 inline-flex items-center gap-1"
        >
          <Plus size={14} />
          <span>Ajouter</span>
        </button>
      </div>

      {showAdd && (
        <form onSubmit={handleAdd} className="p-3 bg-slate-50 rounded-2xl border border-slate-200 space-y-2">
          <input
            type="text"
            required
            placeholder="Désignation de la prestation"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Unité (h, u, m²)"
              value={unit}
              onChange={(e) => setUnit(e.target.value)}
              className="w-24 bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs text-center text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <input
              type="number"
              min="0"
              step="1"
              value={price}
              onChange={(e) => setPrice(Number(e.target.value))}
              className="flex-1 bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs text-right text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button type="submit" className="px-3 py-1.5 bg-blue-600 text-white rounded-lg text-xs font-bold">
              OK
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="py-6 text-center text-xs text-slate-400 flex items-center justify-center gap-2">
          <Loader2 size={14} className="animate-spin text-blue-600" />
          <span>Chargement du catalogue...</span>
        </div>
      ) : items.length === 0 ? (
        <div className="py-6 text-center text-xs text-slate-400">
          <span>Aucun article pré-enregistré. Cliquez sur Ajouter pour vos prix récurrents.</span>
        </div>
      ) : (
        <div className="space-y-2 max-h-48 overflow-y-auto">
          {items.map((item) => (
            <div key={item.id} className="p-2.5 bg-slate-50 rounded-xl flex justify-between items-center text-xs">
              <span className="font-semibold text-slate-800 truncate mr-2">{item.title}</span>
              <span className="font-bold text-blue-600 shrink-0">{item.unit_price_ht} € / {item.unit}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
