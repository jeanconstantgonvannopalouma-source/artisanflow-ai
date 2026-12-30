"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";
import {
  ShieldAlert,
  AlertTriangle,
  Send,
  Download,
  Clock,
  Building2,
  CheckCircle2,
  RefreshCw,
  Scale,
  Sparkles
} from "lucide-react";

import { API_BASE } from "@/services/api";
const DEFAULT_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface ReminderItem {
  invoice_id: string;
  invoice_number: string;
  client_name: string;
  client_email: string;
  client_phone?: string;
  total_ttc: number;
  due_date: string;
  days_overdue: number;
  level: number;
  interest_amount: number;
  fixed_indemnity: number;
  total_with_penalties: number;
}

interface RemindersData {
  count: number;
  total_principal_unpaid: number;
  total_penalties_applicable: number;
  total_recoverable: number;
  items: ReminderItem[];
}

interface RemindersQueueProps {
  tenantId?: string;
  refreshTrigger?: number;
  onUpdated?: () => void;
}

export default function RemindersQueue({
  tenantId = DEFAULT_TENANT,
  refreshTrigger,
  onUpdated
}: RemindersQueueProps) {
  const [data, setData] = useState<RemindersData | null>(null);
  const [loading, setLoading] = useState(true);
  const [sendingId, setSendingId] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const fetchReminders = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`${API_BASE}/reminders/pending?tenant_id=${tenantId}`);
      setData(res.data);
    } catch (err) {
      console.error("Erreur chargement relances:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReminders();
  }, [tenantId, refreshTrigger]);

  const handleSendReminder = async (item: ReminderItem) => {
    try {
      setSendingId(item.invoice_id);
      const res = await axios.post(`${API_BASE}/reminders/send/${item.invoice_id}`);
      setSuccessMsg(`✉️ Relance Niveau ${item.level} envoyée à ${item.client_name} (${res.data?.recipient || item.client_email}) !`);
      setTimeout(() => setSuccessMsg(null), 5000);
      fetchReminders();
      onUpdated?.();
    } catch (err: any) {
      console.error("Erreur envoi relance:", err);
      alert(err.response?.data?.detail || "Erreur lors de l'envoi de la relance.");
    } finally {
      setSendingId(null);
    }
  };

  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 backdrop-blur shadow-xl space-y-6">

      {/* En-tête avec métriques globales */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-slate-800 pb-5">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-rose-500/10 border border-rose-500/30 rounded-xl flex items-center justify-center text-rose-400">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              Recouvrement & Relances d&apos;Impayés
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
                Art. L.441-10 C.Com
              </span>
            </h2>
            <p className="text-xs text-slate-400">
              Application automatique des 40 € forfaitaires + intérêts journaliers (taux légal × 3)
            </p>
          </div>
        </div>

        <button
          onClick={fetchReminders}
          disabled={loading}
          className="p-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-medium transition flex items-center gap-1.5 border border-slate-700"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Actualiser
        </button>
      </div>

      {/* Notification Toast */}
      {successMsg && (
        <div className="p-3.5 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs font-medium flex items-center gap-2 animate-fadeIn">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Cartes Récapitulatives Trésorerie */}
      {data && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-3.5">
            <span className="text-xs text-slate-400 block mb-1">Principal Impayé</span>
            <span className="text-lg font-bold text-white">{data.total_principal_unpaid.toFixed(2)} € TTC</span>
          </div>
          <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-3.5">
            <span className="text-xs text-amber-400 flex items-center gap-1 mb-1">
              <Scale className="w-3.5 h-3.5" /> Pénalités Légales
            </span>
            <span className="text-lg font-bold text-amber-400">
              {data.total_penalties_applicable > 0 ? `+${data.total_penalties_applicable.toFixed(2)} €` : "0.00 €"}
            </span>
          </div>
          <div className={data.total_recoverable > 0 ? "bg-gradient-to-br from-rose-950/30 to-slate-950/60 border border-rose-500/30 rounded-xl p-3.5" : "bg-slate-950/60 border border-slate-800 rounded-xl p-3.5"}>
            <span className={data.total_recoverable > 0 ? "text-xs text-rose-300 block mb-1" : "text-xs text-slate-400 block mb-1"}>
              Total Exigible à Recouvrer
            </span>
            <span className={data.total_recoverable > 0 ? "text-lg font-black text-rose-400" : "text-lg font-bold text-slate-300"}>
              {data.total_recoverable.toFixed(2)} € TTC
            </span>
          </div>
        </div>
      )}
      {/* Liste des Factures en retard */}
      {loading ? (
        <div className="py-12 text-center text-slate-400 text-xs flex items-center justify-center gap-2">
          <div className="w-4 h-4 border-2 border-slate-400 border-t-transparent rounded-full animate-spin" />
          Calcul des pénalités et analyse de la trésorerie...
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="py-10 text-center bg-slate-950/40 rounded-xl border border-slate-800/80 space-y-2">
          <CheckCircle2 className="w-8 h-8 text-emerald-400 mx-auto" />
          <p className="text-sm font-semibold text-slate-200">Aucun retard de paiement constaté !</p>
          <p className="text-xs text-slate-400">Toutes vos factures échues sont à jour de règlement.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {data.items.map((item) => {
            const isLevel3 = item.level === 3;
            const isLevel2 = item.level === 2;

            const badgeBg = isLevel3
              ? "bg-rose-500/10 text-rose-400 border-rose-500/30 animate-pulse"
              : isLevel2
              ? "bg-amber-500/10 text-amber-400 border-amber-500/30"
              : "bg-sky-500/10 text-sky-400 border-sky-500/30";

            const badgeText = isLevel3
              ? `🔴 Niveau 3 : Mise en Demeure (J+${item.days_overdue})`
              : isLevel2
              ? `🟠 Niveau 2 : Relance Ferme (J+${item.days_overdue})`
              : `🔵 Niveau 1 : Rappel Amiable (J+${item.days_overdue})`;

            return (
              <div
                key={item.invoice_id}
                className={`p-4 rounded-xl border transition ${
                  isLevel3
                    ? "bg-rose-950/20 border-rose-500/40 hover:border-rose-500/60"
                    : "bg-slate-950/50 border-slate-800 hover:border-slate-700"
                } flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4`}
              >
                {/* Infos Facture & Client */}
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono font-bold text-white text-sm">{item.invoice_number}</span>
                    <span className={`px-2 py-0.5 rounded-full text-xs font-semibold border ${badgeBg}`}>
                      {badgeText}
                    </span>
                  </div>

                  <p className="text-xs text-slate-300 flex items-center gap-2">
                    <Building2 className="w-3.5 h-3.5 text-slate-400" />
                    <span className="font-medium text-white">{item.client_name}</span>
                    <span className="text-slate-500">({item.client_email})</span>
                  </p>

                  <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3" /> Échue le : {item.due_date}
                    </span>
                    <span>•</span>
                    <span>Principal : <b className="text-slate-200">{item.total_ttc.toFixed(2)} €</b></span>
                    <span>•</span>
                    <span className="text-amber-400">Pénalités : +{(item.interest_amount + item.fixed_indemnity).toFixed(2)} €</span>
                  </div>
                </div>

                {/* Montant Total Exigible & Actions */}
                <div className="flex items-center justify-between sm:justify-end gap-3 w-full sm:w-auto border-t sm:border-t-0 pt-3 sm:pt-0 border-slate-800">
                  <div className="text-left sm:text-right">
                    <span className="text-xs text-slate-400 block">Total Exigible</span>
                    <span className="text-base font-black text-rose-400">
                      {item.total_with_penalties.toFixed(2)} € TTC
                    </span>
                  </div>

                  <div className="flex items-center gap-2">
                    {/* Bouton Télécharger LRAR PDF si Niveau 3 ou 2 */}
                    {item.level >= 2 && (
                      <a
                        href={`${API_BASE}/reminders/${item.invoice_id}/formal-notice-pdf`}
                        target="_blank"
                        rel="noreferrer"
                        title="Télécharger la lettre officielle de mise en demeure (PDF)"
                        className="p-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-medium transition border border-slate-700 flex items-center gap-1"
                      >
                        <Download className="w-4 h-4 text-rose-400" />
                        <span className="hidden md:inline">LRAR PDF</span>
                      </a>
                    )}

                    {/* Bouton Relance Email */}
                    <button
                      onClick={() => handleSendReminder(item)}
                      disabled={sendingId === item.invoice_id}
                      className={`py-2 px-3.5 rounded-xl text-xs font-bold transition flex items-center gap-2 shadow-lg ${
                        isLevel3
                          ? "bg-rose-600 hover:bg-rose-500 text-white shadow-rose-900/40"
                          : "bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-900/40"
                      } disabled:opacity-50`}
                    >
                      <Send className="w-3.5 h-3.5" />
                      {sendingId === item.invoice_id ? "Envoi..." : isLevel3 ? "Mise en Demeure" : "Relancer"}
                    </button>
                  </div>
                </div>

              </div>
            );
          })}
        </div>
      )}

    </div>
  );
}

