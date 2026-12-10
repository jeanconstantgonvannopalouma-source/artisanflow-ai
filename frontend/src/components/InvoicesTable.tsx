import React, { useState, useEffect } from 'react';
import { FileText, Download, CheckCircle, Clock, AlertTriangle, Loader2, MessageCircle, Star, ShieldCheck , Mail, Send } from "lucide-react";
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
import { API_BASE } from '@/services/api';
interface Invoice {
  id: string;
  number?: string;
  invoice_number?: string;
  client_name?: string;
  client_phone?: string;
  total_ht?: number;
  total_ttc?: number;
  status: string;
}

const getWhatsAppLink = (phone: string | undefined, text: string) => {
  let cleanPhone = (phone || "").replace(/[^0-9]/g, "");
  if (cleanPhone.startsWith("0")) cleanPhone = "33" + cleanPhone.substring(1);
  const encoded = encodeURIComponent(text);
  return cleanPhone ? `https://wa.me/${cleanPhone}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
};

export default function InvoicesTable({ tenantId = "1f6bab05-2753-49da-a452-1c4ee6ea9a88", refreshTrigger = 0, onPaid }: { tenantId?: string; refreshTrigger?: number; onPaid?: () => void } = {}) {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  
  const [sendingInvId, setSendingInvId] = useState<string | null>(null);

  const handleSendInvoiceEmail = async (invId: string, invNum: string) => {
    try {
      setSendingInvId(invId);
      const res = await axios.post(`${API_BASE}/emails/send-deposit-receipt/${invId}`);
      alert(`✉️ Facture ${invNum} envoyée avec succès par email !\nDestinataire: ${res.data?.recipient || 'Client'}`);
    } catch (err: any) {
      console.error("Erreur envoi facture email:", err);
      alert(err.response?.data?.detail || "Erreur lors de l'envoi de l'email.");
    } finally {
      setSendingInvId(null);
    }
  };

  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [cerfaLoadingId, setCerfaLoadingId] = useState<string | null>(null);
  const [payingId, setPayingId] = useState<string | null>(null);

  const fetchInvoices = async () => {
    try {
      const res = await axios.get(`${API_BASE}/invoices/?tenant_id=${TENANT_ID}`);
      const list = Array.isArray(res.data) ? res.data : (res.data.items || []);
      setInvoices(list);
    } catch (e) {
      console.error("Erreur chargement factures:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvoices();
    const handleRefresh = () => fetchInvoices();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const handleDownloadPdf = async (id: string, number?: string) => {
    setDownloadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/invoices/${id}/pdf`, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `Facture_${number || id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur telechargement PDF facture:", e);
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDownloadCerfa = async (id: string, number?: string) => {
    setCerfaLoadingId(id);
    try {
      const res = await axios.get(`${API_BASE}/invoices/${id}/cerfa-tva-pdf`, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `Cerfa_TVA_Reduite_${number || id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur telechargement Cerfa TVA:", e);
    } finally {
      setCerfaLoadingId(null);
    }
  };

  const handleMarkPaid = async (id: string) => {
    setPayingId(id);
    try {
      await axios.post(`${API_BASE}/invoices/${id}/pay`);
      fetchInvoices();
      window.dispatchEvent(new Event('refreshDashboard'));
    } catch (e) {
      console.error("Erreur encaissement facture:", e);
    } finally {
      setPayingId(null);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse">
        <div className="h-6 bg-slate-200 rounded w-1/4 mb-4"></div>
        <div className="h-12 bg-slate-100 rounded"></div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
      <div className="p-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-blue-100 text-blue-700 rounded-lg">
            <FileText size={22} />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">Factures Récentes</h3>
            <p className="text-xs text-slate-500">Encaissement 1-clic, Booster d'Avis Google 5★ et Attestations Cerfa TVA</p>
          </div>
        </div>
        <span className="px-3 py-1 bg-blue-50 text-blue-700 font-bold text-xs rounded-full border border-blue-200">
          {invoices.length} factures
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-400 bg-slate-50/30">
              <th className="py-3.5 px-6">N° Facture</th>
              <th className="py-3.5 px-6">Client</th>
              <th className="py-3.5 px-6 text-right">Montant TTC</th>
              <th className="py-3.5 px-6 text-center">Statut</th>
              <th className="py-3.5 px-6 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {invoices.map((inv) => {
              const num = inv.number || inv.invoice_number || "FAC-2025";
              const isPaid = inv.status?.toLowerCase() === 'paid' || inv.status?.toLowerCase() === 'payée';
              const isOverdue = inv.status?.toLowerCase() === 'overdue' || inv.status?.toLowerCase() === 'en retard';
              const amount = (inv.total_ttc || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 });
              
              const waFactureText = `Bonjour ${inv.client_name || ''},\n\nnous vous transmettons votre facture n° ${num} d'un montant de ${amount} € TTC pour les travaux réalisés.\n\nMerci pour votre confiance !`;
              const waReviewText = `Bonjour ${inv.client_name || ''},\n\nNous vous remercions chaleureusement pour le règlement de votre facture n° ${num}.\n\nVotre satisfaction est notre priorité ! Pourriez-vous nous accorder 30 secondes pour laisser un avis 5 étoiles sur notre fiche Google ? Cela aide énormément notre entreprise artisanale locale :\nhttps://g.page/r/marc-plomberie/review\n\nMerci d'avance et à votre service !\nMarc Plomberie SARL`;

              return (
                <tr key={inv.id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-4 px-6 font-mono font-bold text-slate-900">{num}</td>
                  <td className="py-4 px-6 font-medium text-slate-800">{inv.client_name || "Client"}</td>
                  <td className="py-4 px-6 text-right font-bold text-slate-900">{amount} €</td>
                  <td className="py-4 px-6 text-center">
                    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold ${
                      isPaid
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : isOverdue
                          ? 'bg-rose-50 text-rose-700 border border-rose-200'
                          : 'bg-amber-50 text-amber-700 border border-amber-200'
                    }`}>
                      {isPaid ? <CheckCircle size={13} /> : isOverdue ? <AlertTriangle size={13} /> : <Clock size={13} />}
                      {isPaid ? 'Payée' : isOverdue ? 'En retard' : 'En attente'}
                    </span>
                  </td>
                  <td className="py-4 px-6 text-right">
                    <div className="flex items-center justify-end gap-2">
                      {isPaid ? (
                        <>
                          <a
                            href={getWhatsAppLink(inv.client_phone, waReviewText)}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="px-3 py-1.5 bg-amber-500 hover:bg-amber-600 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 shadow-sm"
                            title="Envoyer une demande d'avis 5 étoiles Google par WhatsApp"
                          >
                            <Star size={13} className="fill-white" />
                            Avis Google ★
                          </a>

                          <button
                            onClick={() => handleDownloadCerfa(inv.id, num)}
                            disabled={cerfaLoadingId === inv.id}
                            className="px-2.5 py-1.5 bg-slate-100 hover:bg-emerald-50 hover:text-emerald-700 text-slate-700 rounded-lg text-xs font-semibold transition-all flex items-center gap-1 border border-slate-200"
                            title="Télécharger l'Attestation Simplifiée de TVA Réduite Cerfa 13948"
                          >
                            {cerfaLoadingId === inv.id ? <Loader2 size={13} className="animate-spin" /> : <ShieldCheck size={13} />}
                            Cerfa TVA
                          </button>
                        </>
                      ) : (
                        <>
                          <button
                            onClick={() => handleMarkPaid(inv.id)}
                            disabled={payingId === inv.id}
                            className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                          >
                            {payingId === inv.id ? <Loader2 size={13} className="animate-spin" /> : <CheckCircle size={13} />}
                            Encaisser
                          </button>

                          <a
                            href={getWhatsAppLink(inv.client_phone, waFactureText)}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="px-2.5 py-1.5 bg-emerald-500 hover:bg-emerald-600 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1 shadow-sm"
                            title="Transmettre par WhatsApp"
                          >
                            <MessageCircle size={13} />
                          </a>
                        </>
                      )}

                      <button
                        onClick={() => handleDownloadPdf(inv.id, num)}
                        disabled={downloadingId === inv.id}
                        className="px-2.5 py-1.5 bg-slate-100 hover:bg-blue-50 hover:text-blue-600 text-slate-700 rounded-lg text-xs font-semibold transition-all flex items-center gap-1 border border-slate-200"
                        title="Télécharger le PDF légal"
                      >
                        {downloadingId === inv.id ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}
                        PDF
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
  );
}