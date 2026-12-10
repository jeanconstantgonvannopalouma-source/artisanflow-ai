import os

sign_page_dir = os.path.join("..", "frontend", "src", "app", "sign", "[id]")
os.makedirs(sign_page_dir, exist_ok=True)
sign_page_path = os.path.join(sign_page_dir, "page.tsx")

code = '''"use client";

import React, { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import axios from "axios";
import {
  FileCheck2, ShieldCheck, CheckCircle2, Building2, MapPin,
  Calendar, Phone, CreditCard, Sparkles, AlertCircle, ArrowDownCircle
} from "lucide-react";
import SignaturePad from "@/components/SignaturePad";

const API_BASE = "http://127.0.0.1:8000/api/v1";

interface QuotePublicData {
  id: string;
  quote_number: string;
  status: string;
  issue_date?: string;
  validity_date?: string;
  client_name: string;
  client_address: string;
  client_phone?: string;
  items: Array<{
    title: string;
    description?: string;
    quantity: number;
    unit: string;
    unit_price_ht: number;
    vat_rate: number;
    total_ht: number;
  }>;
  total_ht: number;
  total_tva: number;
  total_ttc: number;
  deposit_30_ttc: number;
  signed_at?: string;
  signer_name?: string;
  signature_data?: string;
  company: {
    company_name: string;
    trade: string;
    siret: string;
    decennial_insurance_name: string;
    decennial_policy: string;
    iban: string;
    bic: string;
  };
}

export default function PublicSignPage() {
  const params = useParams();
  const quoteId = params?.id as string;

  const [quote, setQuote] = useState<QuotePublicData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [signerName, setSignerName] = useState("");
  const [signing, setSigning] = useState(false);
  const [successSigned, setSuccessSigned] = useState(false);

  const fetchQuote = async () => {
    if (!quoteId) return;
    try {
      setLoading(true);
      const res = await axios.get(`${API_BASE}/quotes/${quoteId}/public`);
      setQuote(res.data);
      if (res.data.client_name) {
        setSignerName(res.data.client_name);
      }
    } catch (err: any) {
      setError("Devis introuvable, expiré ou lien invalide.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuote();
  }, [quoteId]);

  const handleSaveSignature = async (sigDataUrl: string) => {
    if (!quoteId) return;
    try {
      setSigning(true);
      await axios.post(`${API_BASE}/quotes/${quoteId}/sign`, {
        signature_data: sigDataUrl,
        signer_name: signerName || quote?.client_name || "Client"
      });
      setSuccessSigned(true);
      fetchQuote();
    } catch (err: any) {
      alert("Erreur lors de la validation de la signature.");
    } finally {
      setSigning(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
        <div className="bg-white p-8 rounded-2xl shadow-md text-center max-w-sm w-full">
          <div className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-slate-600 font-semibold text-sm">Chargement sécurisé du devis...</p>
        </div>
      </div>
    );
  }

  if (error || !quote) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
        <div className="bg-white p-8 rounded-2xl shadow-md text-center max-w-md w-full">
          <AlertCircle className="w-12 h-12 text-rose-500 mx-auto mb-3" />
          <h2 className="text-lg font-bold text-slate-900 mb-1">Document Introuvable</h2>
          <p className="text-sm text-slate-500">{error || "Ce devis n'est plus accessible."}</p>
        </div>
      </div>
    );
  }

  const isSigned = quote.status === "signed" || successSigned;

  return (
    <div className="min-h-screen bg-slate-100 text-slate-800 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-3xl mx-auto space-y-6">
        {/* Top Notification Banner */}
        <div className="bg-gradient-to-r from-blue-700 to-indigo-800 text-white rounded-2xl p-5 shadow-lg flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-white/10 rounded-xl">
              <FileCheck2 className="w-6 h-6 text-white" />
            </div>
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-blue-200">
                Espace Validation Client Sécurisé
              </span>
              <h1 className="text-lg font-black tracking-tight">{quote.quote_number}</h1>
            </div>
          </div>
          <div>
            {isSigned ? (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-emerald-500 text-white">
                <CheckCircle2 className="w-4 h-4" /> Devis Signé
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-amber-400 text-slate-950">
                En attente de signature
              </span>
            )}
          </div>
        </div>

        {/* Quote Document Card */}
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 sm:p-8">
          {/* Header Info: Company & Client */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 pb-6 border-b border-slate-200">
            {/* Company info */}
            <div>
              <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Entreprise</div>
              <div className="text-base font-black text-slate-900">{quote.company.company_name}</div>
              <p className="text-xs text-blue-600 font-semibold">{quote.company.trade}</p>
              <p className="text-xs text-slate-500 mt-1">SIRET : {quote.company.siret}</p>
              {quote.company.decennial_insurance_name && (
                <div className="mt-2 text-[11px] text-slate-500 flex items-center gap-1.5">
                  <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
                  <span>
                    Décennale : {quote.company.decennial_insurance_name} ({quote.company.decennial_policy})
                  </span>
                </div>
              )}
            </div>

            {/* Client info */}
            <div className="sm:text-right">
              <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Client Destinataire</div>
              <div className="text-base font-bold text-slate-900">{quote.client_name}</div>
              <p className="text-xs text-slate-500 mt-0.5">{quote.client_address}</p>
              {quote.client_phone && <p className="text-xs text-slate-500">{quote.client_phone}</p>}
              <div className="mt-2 text-[11px] text-slate-400">
                Date d'émission : {quote.issue_date || "Aujourd'hui"}
              </div>
            </div>
          </div>

          {/* Line Items Table */}
          <div className="mt-6">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">
              Détail des Travaux & Prestations
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-400 font-semibold">
                    <th className="py-2.5">Description</th>
                    <th className="py-2.5 text-center">Qté</th>
                    <th className="py-2.5 text-right">P.U HT</th>
                    <th className="py-2.5 text-center">TVA</th>
                    <th className="py-2.5 text-right">Total HT</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {quote.items?.map((it, idx) => (
                    <tr key={idx} className="hover:bg-slate-50">
                      <td className="py-3 pr-2 font-medium text-slate-800">
                        <div>{it.title}</div>
                        {it.description && <div className="text-[11px] text-slate-400 font-normal">{it.description}</div>}
                      </td>
                      <td className="py-3 text-center text-slate-600 font-medium">
                        {it.quantity} {it.unit}
                      </td>
                      <td className="py-3 text-right text-slate-600 font-mono">
                        {it.unit_price_ht?.toFixed(2)} €
                      </td>
                      <td className="py-3 text-center text-slate-500">{it.vat_rate}%</td>
                      <td className="py-3 text-right font-bold text-slate-900 font-mono">
                        {(it.total_ht || it.quantity * it.unit_price_ht)?.toFixed(2)} €
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Totals Section */}
          <div className="mt-6 pt-4 border-t border-slate-200 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-slate-50 p-4 rounded-xl">
            <div className="text-xs space-y-1">
              <div className="text-slate-500">
                Total HT : <strong className="text-slate-800 font-mono">{quote.total_ht.toFixed(2)} €</strong>
              </div>
              <div className="text-slate-500">
                TVA : <strong className="text-slate-800 font-mono">{quote.total_tva.toFixed(2)} €</strong>
              </div>
            </div>

            <div className="sm:text-right">
              <div className="text-xs text-slate-500 uppercase font-semibold">Total TTC à Payer</div>
              <div className="text-2xl font-black text-blue-700 font-mono">
                {quote.total_ttc.toLocaleString("fr-FR", { minimumFractionDigits: 2 })} €
              </div>
              <div className="text-xs font-semibold text-emerald-700 mt-0.5">
                Acompte de 30% : <strong>{quote.deposit_30_ttc.toFixed(2)} € TTC</strong>
              </div>
            </div>
          </div>

          {/* SIGNATURE SECTION */}
          <div className="mt-8 pt-6 border-t-2 border-dashed border-slate-200">
            {isSigned ? (
              <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 text-center space-y-4">
                <div className="w-12 h-12 bg-emerald-100 text-emerald-700 rounded-full flex items-center justify-center mx-auto">
                  <CheckCircle2 className="w-7 h-7" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-emerald-900">Devis Validé & Signé avec Succès</h3>
                  <p className="text-xs text-emerald-700 mt-1">
                    Signé par <strong>{quote.signer_name || quote.client_name}</strong> le {quote.signed_at?.slice(0, 10) || "ce jour"}.
                  </p>
                </div>

                {quote.signature_data && (
                  <div className="bg-white p-3 rounded-xl border border-emerald-200 inline-block">
                    <img src={quote.signature_data} alt="Signature client" className="h-20 object-contain mx-auto" />
                  </div>
                )}

                {/* Bank Wire Details for 30% Deposit */}
                {quote.company.iban && (
                  <div className="bg-white p-4 rounded-xl border border-emerald-200 text-left text-xs text-slate-700 space-y-2 mt-4 max-w-md mx-auto">
                    <div className="font-bold text-slate-900 flex items-center gap-1.5 text-sm">
                      <CreditCard className="w-4 h-4 text-emerald-600" />
                      Règlement de l'acompte de 30% ({quote.deposit_30_ttc.toFixed(2)} €)
                    </div>
                    <p className="text-[11px] text-slate-500">
                      Vous pouvez effectuer le virement de l'acompte directement sur le compte professionnel de l'artisan :
                    </p>
                    <div className="bg-slate-50 p-2.5 rounded-lg font-mono text-[11px] select-all border border-slate-200">
                      <div>IBAN : {quote.company.iban}</div>
                      <div>BIC : {quote.company.bic}</div>
                      <div className="text-slate-500 mt-1">Motif : Acompte {quote.quote_number}</div>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-blue-600" />
                  <h3 className="text-base font-bold text-slate-900">
                    Signature Électronique (Bon pour Accord)
                  </h3>
                </div>
                <p className="text-xs text-slate-500">
                  En signant ci-dessous, vous attestez de votre accord sur le descriptif des travaux, les conditions financières et l'exigibilité de l'acompte de 30%.
                </p>

                <SignaturePad
                  signerName={signerName}
                  onSignerNameChange={setSignerName}
                  onSave={handleSaveSignature}
                />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
'''

with open(sign_page_path, "w", encoding="utf-8") as f:
    f.write(code)

print("Page publique de signature client créée avec succès dans src/app/sign/[id]/page.tsx !")
