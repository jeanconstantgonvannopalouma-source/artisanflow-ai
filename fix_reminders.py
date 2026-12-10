import pathlib

cwd = pathlib.Path.cwd().resolve()
root = cwd.parent if cwd.name in ["backend", "frontend"] else cwd

# 1. RemindersQueue.tsx avec blindage complet
reminders_path = root / "frontend" / "src" / "components" / "RemindersQueue.tsx"
reminders_code = """\"use client\";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { BellRing, XCircle, Send } from 'lucide-react';

interface ReminderItem {
  id: string;
  invoice_id: string;
  level: string;
  status: string;
  content: string;
  created_at: string;
}

export function RemindersQueue({
  tenantId,
  refreshTrigger,
  onUpdated,
}: {
  tenantId: string;
  refreshTrigger: number;
  onUpdated?: () => void;
}) {
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [processingId, setProcessingId] = useState<string | null>(null);

  const fetchReminders = async () => {
    try {
      setLoading(true);
      const res = await api.get<ReminderItem[]>(`/reminders/?tenant_id=${tenantId}`);
      setReminders(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error("Erreur chargement relances:", err);
      setReminders([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReminders();
  }, [tenantId, refreshTrigger]);

  const handleApprove = async (id: string) => {
    try {
      setProcessingId(id);
      await api.post(`/reminders/${id}/approve`);
      await fetchReminders();
      onUpdated?.();
    } catch (err) {
      console.error("Erreur validation relance:", err);
      alert("Erreur lors de l'envoi de la relance.");
    } finally {
      setProcessingId(null);
    }
  };

  const handleCancel = async (id: string) => {
    try {
      setProcessingId(id);
      await api.post(`/reminders/${id}/cancel`);
      await fetchReminders();
      onUpdated?.();
    } catch (err) {
      console.error("Erreur annulation relance:", err);
    } finally {
      setProcessingId(null);
    }
  };

  const safeList = Array.isArray(reminders) ? reminders : [];

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-amber-500/10 text-amber-600 flex items-center justify-center">
            <BellRing size={20} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-slate-900">Relances en Attente</h2>
              <span className="px-2 py-0.5 text-xs font-bold bg-amber-100 text-amber-800 rounded-full">
                Human-in-the-Loop ({safeList.length})
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Verifiez et validez avant expedition par email au client
            </p>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-8 text-slate-400 text-sm">Chargement des relances...</div>
      ) : safeList.length === 0 ? (
        <div className="text-center py-8 text-slate-400 text-sm">
          Aucune relance en attente pour le moment.
        </div>
      ) : (
        <div className="space-y-4">
          {safeList.map((r) => {
            const isProcessing = processingId === r.id;
            const isPending = r.status === 'brouillon' || r.status === 'en_attente';

            return (
              <div
                key={r.id}
                className="border border-slate-200 rounded-xl p-4 bg-slate-50/50 hover:bg-slate-50 transition-colors"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-slate-800">
                      Niveau {r.level}
                    </span>
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                        r.status === 'envoyee'
                          ? 'bg-emerald-100 text-emerald-800'
                          : r.status === 'annulee'
                          ? 'bg-slate-200 text-slate-700'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {r.status}
                    </span>
                  </div>
                  <span className="text-xs text-slate-400">
                    {r.created_at ? new Date(r.created_at).toLocaleDateString('fr-FR') : ''}
                  </span>
                </div>

                <p className="text-sm text-slate-700 whitespace-pre-wrap bg-white p-3 rounded-lg border border-slate-100 mb-3">
                  {r.content}
                </p>

                {isPending && (
                  <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
                    <button
                      onClick={() => handleCancel(r.id)}
                      disabled={isProcessing}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:bg-slate-200/60 transition disabled:opacity-50"
                    >
                      <XCircle size={14} /> Ignorer
                    </button>
                    <button
                      onClick={() => handleApprove(r.id)}
                      disabled={isProcessing}
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white shadow-xs transition disabled:opacity-50"
                    >
                      <Send size={14} /> {isProcessing ? "Envoi..." : "Approuver et Envoyer"}
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default RemindersQueue;
"""
reminders_path.write_text(reminders_code, encoding="utf-8")
print("[OK] RemindersQueue.tsx repare et securise.")

# 2. Securisation de QuotesTable.tsx (verification de la presence de export default)
quotes_path = root / "frontend" / "src" / "components" / "QuotesTable.tsx"
if quotes_path.exists():
    qc = quotes_path.read_text(encoding="utf-8")
    if "export default" not in qc:
        quotes_path.write_text(qc + "\n\nexport default QuotesTable;\n", encoding="utf-8")
        print("[OK] QuotesTable.tsx export default verifie.")

# 3. Securisation de InvoicesTable.tsx (verification de la presence de export default)
inv_path = root / "frontend" / "src" / "components" / "InvoicesTable.tsx"
if inv_path.exists():
    ic = inv_path.read_text(encoding="utf-8")
    if "export default" not in ic:
        inv_path.write_text(ic + "\n\nexport default InvoicesTable;\n", encoding="utf-8")
        print("[OK] InvoicesTable.tsx export default verifie.")

print(">>> Reparation terminee avec succes !")
