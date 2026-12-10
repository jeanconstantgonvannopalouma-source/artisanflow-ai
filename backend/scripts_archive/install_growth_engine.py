import os

backend_dir = os.getcwd()

# 1. Ajout de la generation Cerfa TVA dans app/services/pdf_generator.py
pdf_path = os.path.join("app", "services", "pdf_generator.py")
if os.path.exists(pdf_path):
    with open(pdf_path, "r", encoding="utf-8") as f:
        pdf_code = f.read()

    if "generate_cerfa_tva_pdf" not in pdf_code:
        cerfa_method = """
    def generate_cerfa_tva_pdf(self, client_name: str, client_address: str, invoice_number: str, total_ttc: float) -> bytes:
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
        elements = []

        elements.append(Paragraph("<b>ATTESTATION SIMPLIFIÉE DE TVA À TAUX RÉDUIT</b>", self.styles['Title']))
        elements.append(Paragraph("<font size=9 color=grey>Article 279-0 bis du Code Général des Impôts (CGI) - Travaux dans les logements achevés depuis plus de 2 ans</font>", self.custom_style))
        elements.append(Spacer(1, 0.8*cm))

        data_client = [
            [Paragraph("<b>CLIENT / BÉNÉFICIAIRE DES TRAVAUX :</b>", self.custom_style)],
            [Paragraph(f"Nom / Raison Sociale : <b>{client_name}</b><br/>Adresse des travaux : <b>{client_address or 'Adresse du chantier'}</b><br/>Facture / Devis rattaché : <b>{invoice_number}</b> (Montant : {total_ttc:.2f} € TTC)", self.custom_style)]
        ]
        t_cli = Table(data_client, colWidths=[17*cm])
        t_cli.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.whitesmoke),
            ('BOX', (0, 0), (-1, -1), 1, colors.lightgrey),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(t_cli)
        elements.append(Spacer(1, 0.8*cm))

        attest_text = \"\"\"
        <b>1. Nature des locaux :</b><br/>
        Le client atteste sur l'honneur que les travaux sont réalisés dans un local affecté à l'habitation, achevé depuis plus de deux ans à la date de commencement des travaux.<br/><br/>
        <b>2. Taux applicable :</b><br/>
        Les travaux réalisés relèvent du taux réduit de TVA à <b>10%</b> (amélioration, transformation, aménagement et entretien) ou <b>5,5%</b> (rénovation énergétique / RGE).<br/><br/>
        <b>3. Conservation de l'attestation :</b><br/>
        La présente attestation doit être conservée par l'entreprise artisanale et le client jusqu'au 31 décembre de la 5ème année suivant la réalisation des travaux pour justification auprès de l'Administration Fiscale.
        \"\"\"
        elements.append(Paragraph(attest_text, self.custom_style))
        elements.append(Spacer(1, 1.2*cm))

        signatures = [
            [Paragraph("<b>Pour Marc Plomberie SARL</b><br/>(Cachet et signature de l'artisan)", self.custom_style),
             Paragraph("<b>Le Client Bénéficiaire</b><br/>(Mention 'Lu et approuvé' et signature)", self.custom_style)],
            [Paragraph("<br/><br/><i>Marc Plomberie SARL<br/>SIRET 123 456 789 00012</i>", self.custom_style),
             Paragraph("<br/><br/><i>Date : ........................<br/>Signature :</i>", self.custom_style)]
        ]
        t_sig = Table(signatures, colWidths=[8.5*cm, 8.5*cm])
        t_sig.setStyle(TableStyle([
            ('LINEBEFORE', (1, 0), (1, -1), 0.5, colors.lightgrey),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(t_sig)

        doc.build(elements)
        return buffer.getvalue()
"""
        pdf_code = pdf_code.replace("def generate_invoice_pdf", cerfa_method + "\n    def generate_invoice_pdf")
        with open(pdf_path, "w", encoding="utf-8") as f:
            f.write(pdf_code)
        print("OK: Methode generate_cerfa_tva_pdf ajoutee dans pdf_generator.py")

# 2. Ajout de la route /invoices/{id}/cerfa-tva-pdf dans app/routers/invoices.py
inv_router_path = os.path.join("app", "routers", "invoices.py")
if os.path.exists(inv_router_path):
    with open(inv_router_path, "r", encoding="utf-8") as f:
        inv_code = f.read()

    if "cerfa-tva-pdf" not in inv_code:
        cerfa_route = """
@router.get("/{invoice_id}/cerfa-tva-pdf")
def get_cerfa_tva_pdf(invoice_id: str, db: Session = Depends(get_db)):
    sql = text("SELECT * FROM invoices WHERE id::text = :id")
    inv = db.execute(sql, {"id": invoice_id}).mappings().first()
    if not inv:
        raise HTTPException(status_code=404, detail="Facture non trouvée")
    
    from app.services.pdf_generator import PDFGenerator
    gen = PDFGenerator()
    pdf_bytes = gen.generate_cerfa_tva_pdf(
        client_name=inv.get("client_name") or "Client",
        client_address=inv.get("client_address") or "Adresse du chantier",
        invoice_number=inv.get("number") or inv.get("invoice_number") or "FAC-2025",
        total_ttc=float(inv.get("total_ttc") or 0.0)
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Attestation_Cerfa_TVA_{inv.get('number') or invoice_id}.pdf"}
    )
"""
        inv_code = inv_code.strip() + "\n" + cerfa_route
        with open(inv_router_path, "w", encoding="utf-8") as f:
            f.write(inv_code)
        print("OK: Route cerfa-tva-pdf ajoutee dans invoices.py")

# 3. Mise à jour de InvoicesTable.tsx avec Avis Google 5★ et Bouton Cerfa TVA
frontend_dir = os.path.join("..", "frontend") if os.path.basename(os.getcwd()) == "backend" else "frontend"
invoices_comp_path = os.path.join(frontend_dir, "src", "components", "InvoicesTable.tsx")

invoices_content = """
import React, { useState, useEffect } from 'react';
import { FileText, Download, CheckCircle, Clock, AlertTriangle, Loader2, MessageCircle, Star, ShieldCheck } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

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

export default function InvoicesTable() {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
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
              
              const waFactureText = `Bonjour ${inv.client_name || ''},\\n\\nMarc Plomberie SARL vous transmet votre facture n° ${num} d'un montant de ${amount} € TTC pour les travaux réalisés.\\n\\nMerci pour votre confiance !`;
              const waReviewText = `Bonjour ${inv.client_name || ''},\\n\\nNous vous remercions chaleureusement pour le règlement de votre facture n° ${num}.\\n\\nVotre satisfaction est notre priorité ! Pourriez-vous nous accorder 30 secondes pour laisser un avis 5 étoiles sur notre fiche Google ? Cela aide énormément notre entreprise artisanale locale :\\nhttps://g.page/r/marc-plomberie/review\\n\\nMerci d'avance et à votre service !\\nMarc Plomberie SARL`;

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
"""

with open(invoices_comp_path, "w", encoding="utf-8") as f:
    f.write(invoices_content.strip())
print(f"OK: InvoicesTable mis a jour avec Avis Google et Cerfa TVA : {invoices_comp_path}")
