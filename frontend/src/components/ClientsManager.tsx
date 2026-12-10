"use client";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { Mail, Phone, Edit2, Check, X, AlertCircle, UserCheck } from 'lucide-react';

interface Client {
  id: string;
  name: string;
  email: string | null;
  phone: string | null;
  address: string | null;
  invoices_count: number;
  unpaid_total: number;
}

export function ClientsManager({ tenantId }: { tenantId: string }) {
  const [clients, setClients] = useState<Client[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editForm, setEditForm] = useState({ email: '', phone: '' });
  const [saving, setSaving] = useState(false);

  const fetchClients = async () => {
    try {
      setLoading(true);
      const res = await api.get<Client[]>(`/clients/?tenant_id=${tenantId}`);
      setClients(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error("Erreur chargement clients:", err);
      setClients([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClients();
  }, [tenantId]);

  const startEdit = (c: Client) => {
    setEditingId(c.id);
    setEditForm({ email: c.email || '', phone: c.phone || '' });
  };

  const cancelEdit = () => {
    setEditingId(null);
  };

  const saveEdit = async (clientId: string) => {
    try {
      setSaving(true);
      await api.put(`/clients/${clientId}`, editForm);
      setEditingId(null);
      await fetchClients();
    } catch (err) {
      console.error("Erreur sauvegarde client:", err);
      alert("Erreur lors de la sauvegarde.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-100">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Répertoire & Contacts Clients</h2>
          <p className="text-sm text-slate-500 mt-0.5">
            Renseignez les emails pour l envoi automatique des relances avec facture jointe.
          </p>
        </div>
        <div className="flex items-center gap-2 bg-blue-50 text-blue-700 px-3.5 py-2 rounded-xl text-xs font-semibold">
          <UserCheck size={16} />
          <span>{clients.length} client(s) enregistrés</span>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12 text-slate-400 text-sm">Chargement des clients...</div>
      ) : clients.length === 0 ? (
        <div className="text-center py-12 text-slate-400 text-sm">
          Aucun client répertorié. Uploadez un document pour créer vos clients automatiquement.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-100 text-[12px] font-semibold text-slate-400 uppercase tracking-wider">
                <th className="py-3 px-4">Client</th>
                <th className="py-3 px-4">Email pour Relances</th>
                <th className="py-3 px-4">Téléphone</th>
                <th className="py-3 px-4">Factures</th>
                <th className="py-3 px-4">Impayés</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {clients.map((c) => {
                const isEditing = editingId === c.id;

                return (
                  <tr key={c.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-4 px-4 font-semibold text-slate-900">{c.name}</td>

                    <td className="py-4 px-4">
                      {isEditing ? (
                        <input
                          type="email"
                          placeholder="client@domaine.fr"
                          value={editForm.email}
                          onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
                          className="px-3 py-1.5 border border-blue-400 rounded-lg text-sm w-full focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                        />
                      ) : c.email ? (
                        <div className="flex items-center gap-2 text-slate-700">
                          <Mail size={15} className="text-emerald-500" />
                          <span>{c.email}</span>
                        </div>
                      ) : (
                        <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 text-xs font-medium border border-amber-200/60">
                          <AlertCircle size={13} />
                          <span>Email manquant</span>
                        </div>
                      )}
                    </td>

                    <td className="py-4 px-4 text-slate-600">
                      {isEditing ? (
                        <input
                          type="text"
                          placeholder="06 12 34 56 78"
                          value={editForm.phone}
                          onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })}
                          className="px-3 py-1.5 border border-blue-400 rounded-lg text-sm w-full focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                        />
                      ) : c.phone ? (
                        <div className="flex items-center gap-2 text-slate-700">
                          <Phone size={15} className="text-slate-400" />
                          <span>{c.phone}</span>
                        </div>
                      ) : (
                        <span className="text-slate-300">-</span>
                      )}
                    </td>

                    <td className="py-4 px-4 text-slate-600 font-medium">
                      {c.invoices_count ?? 0}
                    </td>

                    <td className="py-4 px-4 font-semibold">
                      {(c.unpaid_total ?? 0) > 0 ? (
                        <span className="text-red-600">{(c.unpaid_total ?? 0).toFixed(2)} €</span>
                      ) : (
                        <span className="text-emerald-600">0.00 €</span>
                      )}
                    </td>

                    <td className="py-4 px-4 text-right">
                      {isEditing ? (
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => saveEdit(c.id)}
                            disabled={saving}
                            className="inline-flex items-center gap-1 bg-blue-600 text-white px-3 py-1.5 rounded-lg text-xs font-semibold hover:bg-blue-700 transition"
                          >
                            <Check size={14} /> Enregistrer
                          </button>
                          <button
                            onClick={cancelEdit}
                            className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg transition"
                          >
                            <X size={16} />
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={() => startEdit(c)}
                          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-blue-600 bg-slate-100 hover:bg-blue-50 px-3 py-1.5 rounded-lg transition"
                        >
                          <Edit2 size={13} /> Modifier
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default ClientsManager;
