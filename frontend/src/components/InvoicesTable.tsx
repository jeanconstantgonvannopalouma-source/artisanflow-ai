"use client";

import React, { useState, useEffect } from "react";
import { supabase } from "@/lib/supabaseClient";
import {
  FileText, Download, CheckCircle2, Clock, AlertTriangle, Loader2,
  Receipt, CreditCard, Trash2, CheckCircle
} from "lucide-react";

interface Invoice {
  id: string;
  invoice_number: string;
  client_id?: string;
  clients?: { name?: string; email?: string; phone?: string };
  total_ht: number;
  total_tva: number;
  total_ttc: number;
  status: "draft" | "pending" | "paid" | "overdue";
  due_date: string;
  created_at: string;
}

interface InvoicesTableProps {
  tenantId?: string;
  refreshTrigger?: number;
  onPaid?: () => void;
}

export default function InvoicesTable({
  tenantId,
  refreshTrigger = 0,
  onPaid,
}: InvoicesTableProps) {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionSuccessMsg, setActionSuccessMsg] = useState<string | null>(null);

  const fetchInvoices = async () => {
    if (!tenantId) {
      setInvoices([]);
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      const { data, error } = await supabase
        .from("invoices")
        .select(`
          id,
          invoice_number,
          client_id,
          total_ht,
          total_tva,
          total_ttc,
          status,
          due_date,
          created_at,
          clients (
            name,
            email,
            phone
          )
        `)
        .eq("tenant_id", tenantId)
        .order("created_at", { ascending: false });

      if (error) throw error;
      setInvoices((data as any) || []);
    } catch (err) {
      console.error("Erreur chargement factures :", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvoices();
  }, [tenantId, refreshTrigger]);

  const handleMarkAsPaid = async (invoiceId: string, invoiceNumber: string) => {
    if (!tenantId) return;

    try {
      const { error } = await supabase
        .from("invoices")
        .update({ status: "paid" })
        .eq("id", invoiceId)
        .eq("tenant_id", tenantId);

      if (error) throw error;

      setActionSuccessMsg(`Facture ${invoiceNumber} marquée comme Payée.`);
      setTimeout(() => setActionSuccessMsg(null), 3000);
      if (onPaid) onPaid();
      await fetchInvoices();
    } catch (err) {
      console.error("Erreur mise à jour facture:", err);
      alert("Erreur lors de la validation du paiement.");
    }
  };

  const handleDeleteInvoice = async (invoiceId: string, invoiceNumber: string) => {
    if (!confirm(`Supprimer la facture ${invoiceNumber} ?`)) return;

    try {
      const { error } = await supabase
        .from("invoices")
        .delete()
        .eq("id", invoiceId)
        .eq("tenant_id", tenantId);

      if (error) throw error;

      setActionSuccessMsg(`Facture ${invoiceNumber} supprimée.`);
      setTimeout(() => setActionSuccessMsg(null), 3000);
      await fetchInvoices();
    } catch (err) {
      console.error("Erreur suppression facture:", err);
      alert("Impossible de supprimer cette facture.");
    }
  };

  return (
    <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm space-y-6">
      <div>
        <h2 className="text-lg font-black text-slate-900 flex items-center gap-2">
          <Receipt size={20} className="text-blue-600" />
          <span>Factures & Règlements BTP</span>
        </h2>
        <p className="text-xs text-slate-500 mt-1">
          Suivi des encaissements, TVA et conformité Factur-X.
        </p>
      </div>

      {actionSuccessMsg && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl flex items-center gap-2 text-emerald-800 text-xs font-semibold">
          <CheckCircle size={16} className="text-emerald-600 shrink-0" />
          <span>{actionSuccessMsg}</span>
        </div>
      )}

      {loading ? (
        <div className="py-12 text-center text-slate-400 text-xs font-medium flex items-center justify-center gap-2">
          <Loader2 size={16} className="animate-spin text-blue-600" />
          <span>Chargement sécurisé des factures...</span>
        </div>
      ) : invoices.length === 0 ? (
        <div className="py-12 text-center border-2 border-dashed border-slate-200 rounded-2xl">
          <Receipt size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-xs font-semibold text-slate-600">Aucune facture émise</p>
          <p className="text-[11px] text-slate-400 mt-1">Vos factures créées depuis les devis signés apparaîtront ici.</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-100 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                <th className="pb-3 px-2">Numéro</th>
                <th className="pb-3 px-2">Client</th>
                <th className="pb-3 px-2">Échéance</th>
                <th className="pb-3 px-2">Montant TTC</th>
                <th className="pb-3 px-2">Statut</th>
                <th className="pb-3 px-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-medium text-slate-700">
              {invoices.map((inv) => {
                const isPaid = inv.status === "paid";
                const isOverdue = inv.status === "overdue" || (!isPaid && new Date(inv.due_date) < new Date());

                return (
                  <tr key={inv.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-2 font-bold text-slate-900">
                      <span>{inv.invoice_number}</span>
                      <span className="block text-[10px] text-slate-400 font-normal">
                        Émise le {new Date(inv.created_at).toLocaleDateString("fr-FR")}
                      </span>
                    </td>

                    <td className="py-3 px-2 font-bold text-slate-900">
                      {inv.clients?.name || "Client"}
                    </td>

                    <td className="py-3 px-2 text-slate-500">
                      {inv.due_date ? new Date(inv.due_date).toLocaleDateString("fr-FR") : "30 jours"}
                    </td>

                    <td className="py-3 px-2 font-black text-slate-900">
                      {Number(inv.total_ttc || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
                    </td>

                    <td className="py-3 px-2">
                      {isPaid ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-50 text-emerald-700 font-bold rounded-lg text-[10px] border border-emerald-200">
                          <CheckCircle2 size={12} />
                          <span>Payée</span>
                        </span>
                      ) : isOverdue ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-rose-50 text-rose-700 font-bold rounded-lg text-[10px] border border-rose-200">
                          <AlertTriangle size={12} />
                          <span>En retard</span>
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-amber-50 text-amber-700 font-bold rounded-lg text-[10px] border border-amber-200">
                          <Clock size={12} />
                          <span>En attente</span>
                        </span>
                      )}
                    </td>

                    <td className="py-3 px-2 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        {!isPaid && (
                          <button
                            type="button"
                            onClick={() => handleMarkAsPaid(inv.id, inv.invoice_number)}
                            title="Marquer comme payée"
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-[10px] font-bold transition shadow-sm"
                          >
                            <CreditCard size={12} />
                            <span>Paiement reçu</span>
                          </button>
                        )}

                        <button
                          type="button"
                          onClick={() => handleDeleteInvoice(inv.id, inv.invoice_number)}
                          title="Supprimer la facture"
                          className="p-2 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition"
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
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
