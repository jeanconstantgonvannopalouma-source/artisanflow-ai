"use client";

import React, { useState, useEffect } from "react";
import {
  FileText,
  Download,
  CheckCircle2,
  Clock,
  AlertTriangle,
  Loader2,
  MessageCircle,
  Star,
  ShieldCheck,
  Mail,
  Send,
  Code2,
  Receipt,
  Sparkles,
  CreditCard
} from "lucide-react";
import axios from "axios";
import { API_BASE } from "@/services/api";

const DEFAULT_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface Invoice {
  id: string;
  number?: string;
  invoice_number?: string;
  client_name?: string;
  client_phone?: string;
  total_ht?: number;
  total_tva?: number;
  total_ttc?: number;
  status: string;
  created_at?: string;
}

const getWhatsAppLink = (phone: string | undefined, text: string) => {
  let cleanPhone = (phone || "").replace(/[^0-9]/g, "");
  if (cleanPhone.startsWith("0")) cleanPhone = "33" + cleanPhone.substring(1);
  const encoded = encodeURIComponent(text);
  return cleanPhone ? `https://wa.me/${cleanPhone}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
};

export default function InvoicesTable({
  tenantId = DEFAULT_TENANT,
  refreshTrigger = 0,
  onPaid
}: {
  tenantId?: string;
  refreshTrigger?: number;
  onPaid?: () => void;
} = {}) {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [sendingInvId, setSendingInvId] = useState<string | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [cerfaLoadingId, setCerfaLoadingId] = useState<string | null>(null);
  const [xmlLoadingId, setXmlLoadingId] = useState<string | null>(null);
  const [payingId, setPayingId] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const fetchInvoices = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`${API_BASE}/invoices/?tenant_id=${tenantId}`);
      const list = Array.isArray(res.data) ? res.data : res.data.items || [];
      setInvoices(list);
    } catch (e) {
      console.error("Erreur chargement factures :", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvoices();
  }, [tenantId, refreshTrigger]);

  const handleDownloadPdf = async (id: string, number?: string) => {
    setDownloadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/invoices/${id}/pdf`, { responseType: "blob" });
      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `Facture_${number || id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur téléchargement PDF facture :", e);
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDownloadXml = async (id: string, number?: string) => {
    setXmlLoadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/invoices/${id}/facturx-xml`, { responseType: "blob" });
      const blob = new Blob([res.data], { type: "application/xml" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `FacturX_${number || id}.xml`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur téléchargement Factur-X XML :", e);
    } finally {
      setXmlLoadingId(null);
    }
  };

  const handleDownloadCerfa = async (id: string, number?: string) => {
    setCerfaLoadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/invoices/${id}/cerfa-tva-pdf`, { responseType: "blob" });
      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `Cerfa_TVA_Reduite_${number || id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur téléchargement Cerfa TVA :", e);
    } finally {
      setCerfaLoadingId(null);
    }
  };

  const handleSendInvoiceEmail = async (invId: string, invNum: string) => {
    try {
      setSendingInvId(invId);
      const res = await axios.post(`${API_BASE}/emails/send-deposit-receipt/${invId}`);
      setActionMsg(`✉️ Facture ${invNum} envoyée avec succès par email !`);
      setTimeout(() => setActionMsg(null), 4000);
    } catch (err: any) {
      console.error("Erreur envoi facture email :", err);
      alert(err.response?.data?.detail || "Erreur lors de l'envoi de l'email.");
    } finally {
      setSendingInvId(null);
    }
  };

  const handleMarkPaid = async (id: string, invNum: string) => {
    setPayingId(id);
    try {
      await axios.post(`${API_BASE}/invoices/${id}/pay`);
      setActionMsg(`💰 Facture ${invNum} marquée comme encaissée !`);
      setTimeout(() => setActionMsg(null), 4000);
      fetchInvoices();
      if (onPaid) onPaid();
      window.dispatchEvent(new Event("refreshDashboard"));
    } catch (e) {
      console.error("Erreur encaissement facture :", e);
    } finally {
      setPayingId(null);
    }
  };

  if (loading) {
    return (
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-8 text-center text-slate-400">
        <div className="w-6 h-6 border-2 border-emerald-400 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
        <span className="text-xs font-mono uppercase tracking-wider">Chargement des factures certifiées...</span>
      </div>
    );
  }

  if (invoices.length === 0) {
    return (
      <div className="bg-slate-900/40 border border-slate-800/80 rounded-2xl p-10 text-center">
        <Receipt className="w-12 h-12 text-slate-600 mx-auto mb-3" />
        <h3 className="text-base font-semibold text-slate-200">Aucune facture émise</h3>
        <p className="text-xs text-slate-400 mt-1 max-w-md mx-auto">
          Générez une facture d&apos;acompte 30% ou convertissez un devis signé pour commencer votre facturation Factur-X 2027.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {actionMsg && (
        <div className="p-3 bg-emerald-950/60 border border-emerald-500/40 rounded-xl flex items-center gap-2 text-xs text-emerald-300 font-medium animate-in fade-in duration-200">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          <span>{actionMsg}</span>
        </div>
      )}

      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden backdrop-blur shadow-xl">
        <div className="px-5 py-3.5 border-b border-slate-800 flex items-center justify-between bg-slate-900/90">
          <div className="flex items-center gap-2">
            <Receipt className="w-4 h-4 text-emerald-400" />
            <h3 className="font-bold text-xs uppercase tracking-wider text-slate-200">
              Journal des Factures & Encaissements ({invoices.length})
            </h3>
          </div>
          <span className="text-[10px] font-mono text-emerald-400 bg-emerald-500/10 border border-emerald-500/30 px-2 py-0.5 rounded-full">
            Flux XML Factur-X EN 16931
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/80 border-b border-slate-800 text-[10px] uppercase font-mono tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">N° Facture</th>
                <th className="px-4 py-3">Client</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3 text-right">Montant TTC</th>
                <th className="px-4 py-3 text-center">Statut</th>
                <th className="px-4 py-3 text-right">Actions Factur-X</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {invoices.map((inv) => {
                const num = inv.number || inv.invoice_number || `FAC-${inv.id.substring(0, 8)}`;
                const isPaid = inv.status?.toLowerCase() === "paid" || inv.status?.toLowerCase() === "payée";
                const isOverdue = inv.status?.toLowerCase() === "overdue" || inv.status?.toLowerCase() === "en retard";
                const isDeposit = num.includes("AC30");
                const amount = Number(inv.total_ttc || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2 });

                const waFactureText = `Bonjour ${inv.client_name || ""},\n\nNous vous transmettons votre facture n° ${num} d'un montant de ${amount} € TTC pour les travaux réalisés.\n\nMerci pour votre confiance !`;
                const waReviewText = `Bonjour ${inv.client_name || ""},\n\nNous vous remercions pour le règlement de votre facture n° ${num}.\n\nVotre satisfaction est notre priorité ! Pourriez-vous nous accorder 30 secondes pour déposer un avis 5 étoiles sur notre fiche Google ?\n\nMerci d'avance !\nArtisanFlow BTP`;

                return (
                  <tr key={inv.id} className="hover:bg-slate-800/40 transition">
                    <td className="px-4 py-3 font-mono font-bold text-white flex items-center gap-1.5">
                      <FileText className="w-3.5 h-3.5 text-slate-400" />
                      <span>{num}</span>
                    </td>

                    <td className="px-4 py-3 font-medium text-slate-200">
                      {inv.client_name || "Client Particulier"}
                    </td>

                    <td className="px-4 py-3">
                      {isDeposit ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-mono font-semibold bg-amber-500/10 text-amber-300 border border-amber-500/30">
                          <CreditCard className="w-3 h-3" />
                          Acompte 30%
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-mono font-semibold bg-blue-500/10 text-blue-300 border border-blue-500/30">
                          <Receipt className="w-3 h-3" />
                          Solde Travaux
                        </span>
                      )}
                    </td>

                    <td className="px-4 py-3 text-right font-mono font-bold text-emerald-400">
                      {amount} €
                    </td>

                    <td className="px-4 py-3 text-center">
                      <span
                        className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-semibold ${
                          isPaid
                            ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30"
                            : isOverdue
                            ? "bg-rose-500/10 text-rose-400 border border-rose-500/30"
                            : "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                        }`}
                      >
                        {isPaid ? (
                          <CheckCircle2 className="w-3 h-3" />
                        ) : isOverdue ? (
                          <AlertTriangle className="w-3 h-3" />
                        ) : (
                          <Clock className="w-3 h-3" />
                        )}
                        <span>{isPaid ? "Encaissée" : isOverdue ? "En retard" : "En attente"}</span>
                      </span>
                    </td>

                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5 flex-wrap justify-end">
                        {isPaid ? (
                          <>
                            {/* Booster Avis Google 5★ (uniquement à la réception finale des travaux / facture de solde) */}
                            {!isDeposit && (
                              <a
                                href={getWhatsAppLink(inv.client_phone, waReviewText)}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="px-2 py-1 bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border border-amber-500/30 rounded-lg text-[11px] font-bold transition flex items-center gap-1"
                                title="Demander un avis Google 5★ par WhatsApp (fin de chantier)"
                              >
                                <Star className="w-3 h-3 fill-amber-400 text-amber-400" />
                                <span>Avis 5★</span>
                              </a>
                            )}

                            {/* Téléchargement Cerfa TVA */}
                            <button
                              onClick={() => handleDownloadCerfa(inv.id, num)}
                              disabled={cerfaLoadingId === inv.id}
                              className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 rounded-lg text-[11px] font-medium transition flex items-center gap-1"
                              title="Télécharger l'Attestation Simplifiée Cerfa 13948*05 (TVA 10% / 5.5%)"
                            >
                              {cerfaLoadingId === inv.id ? (
                                <Loader2 className="w-3 h-3 animate-spin" />
                              ) : (
                                <ShieldCheck className="w-3 h-3 text-emerald-400" />
                              )}
                              <span>Cerfa</span>
                            </button>
                          </>
                        ) : (
                          <>
                            {/* Action 1-clic Encaisser */}
                            <button
                              onClick={() => handleMarkPaid(inv.id, num)}
                              disabled={payingId === inv.id}
                              className="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-[11px] font-bold transition flex items-center gap-1 shadow-sm"
                            >
                              {payingId === inv.id ? (
                                <Loader2 className="w-3 h-3 animate-spin" />
                              ) : (
                                <CheckCircle2 className="w-3 h-3" />
                              )}
                              <span>Encaisser</span>
                            </button>

                            {/* WhatsApp Relance */}
                            <a
                              href={getWhatsAppLink(inv.client_phone, waFactureText)}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="p-1 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 rounded-lg transition"
                              title="Transmettre par WhatsApp"
                            >
                              <MessageCircle className="w-3.5 h-3.5" />
                            </a>
                          </>
                        )}

                        {/* Télécharger XML Factur-X 2027 */}
                        <button
                          onClick={() => handleDownloadXml(inv.id, num)}
                          disabled={xmlLoadingId === inv.id}
                          className="px-2 py-1 bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 rounded-lg text-[11px] font-mono transition flex items-center gap-1"
                          title="Télécharger le flux XML Factur-X CII EN 16931"
                        >
                          {xmlLoadingId === inv.id ? (
                            <Loader2 className="w-3 h-3 animate-spin" />
                          ) : (
                            <Code2 className="w-3 h-3 text-purple-400" />
                          )}
                          <span>XML</span>
                        </button>

                        {/* Télécharger PDF Facture */}
                        <button
                          onClick={() => handleDownloadPdf(inv.id, num)}
                          disabled={downloadingId === inv.id}
                          className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 rounded-lg text-[11px] font-medium transition flex items-center gap-1"
                          title="Télécharger la Facture PDF"
                        >
                          {downloadingId === inv.id ? (
                            <Loader2 className="w-3 h-3 animate-spin" />
                          ) : (
                            <Download className="w-3 h-3" />
                          )}
                          <span>PDF</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
