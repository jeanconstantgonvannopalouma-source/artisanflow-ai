import os
import sys
import json

sys.path.insert(0, os.path.abspath("."))

from sqlalchemy import text
from app.database import engine

print("1/4 - Mise a jour de la base de donnees (Colonnes JSON items dans quotes et invoices)...")
with engine.connect() as conn:
    conn.execute(text("ALTER TABLE quotes ADD COLUMN IF NOT EXISTS items JSONB DEFAULT '[]'::jsonb;"))
    conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS items JSONB DEFAULT '[]'::jsonb;"))
    conn.commit()
print("   -> Structure JSON des lignes de devis active dans Supabase.")

# 2. Mise a jour du Generateur PDF pour imprimer les lignes d'articles structurees
print("2/4 - Mise a niveau de PDFGenerator (Tableau detaille des prestations A4)...")
pdf_gen_path = os.path.join("app", "services", "pdf_generator.py")

pdf_generator_complete_code = '''import io
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

class PDFGenerator:
    """Moteur de generation PDF conforme au Code de Commerce et CGI francais pour le BTP"""
    
    def generate_quote_pdf(self, quote_data: dict) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm
        )
        
        styles = getSampleStyleSheet()
        normal_style = styles['Normal']
        
        elements = []
        
        # En-tete
        quote_num = quote_data.get('quote_number') or f"DEV-{str(quote_data.get('id', ''))[:6].upper()}"
        created_date = quote_data.get('created_at') or datetime.date.today().strftime('%d/%m/%Y')
        valid_until = (datetime.date.today() + datetime.timedelta(days=30)).strftime('%d/%m/%Y')
        
        header_data = [
            [
                Paragraph("<b>MARC PLOMBERIE SARL</b><br/>124 Avenue des Artisans<br/>75011 Paris<br/>SIRET: 894 561 230 00018<br/>TVA: FR 89 894561230<br/>Tél: 06 12 34 56 78 - contact@marc-plomberie.fr", normal_style),
                Paragraph(f"<font size=16 color='#1e3a8a'><b>DEVIS N° {quote_num}</b></font><br/><b>Date d'émission:</b> {created_date}<br/><b>Validité de l'offre:</b> {valid_until} (30 jours)<br/><b>Objet:</b> Travaux de plomberie sanitaire", normal_style)
            ]
        ]
        header_table = Table(header_data, colWidths=[90 * mm, 90 * mm])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ]))
        elements.append(header_table)
        elements.append(Spacer(1, 10))
        
        # Client Destinataire
        client_name = quote_data.get('client_name', 'Client')
        client_address = quote_data.get('client_address', 'Adresse du chantier')
        client_data = [
            [
                Paragraph("<b>LIEU D'EXÉCUTION DU CHANTIER :</b>", styles['Heading4']),
                Paragraph("<b>CLIENT DESTINATAIRE :</b>", styles['Heading4'])
            ],
            [
                Paragraph(f"{client_address}", normal_style),
                Paragraph(f"<b>{client_name}</b><br/>{client_address}", normal_style)
            ]
        ]
        client_table = Table(client_data, colWidths=[90 * mm, 90 * mm])
        client_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#cbd5e1")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        elements.append(client_table)
        elements.append(Spacer(1, 15))
        
        # Tableau des Prestations / Articles
        items = quote_data.get('items') or []
        table_rows = [
            [
                Paragraph("<b>Désignation des prestations & fournitures</b>", normal_style),
                Paragraph("<b>Qté</b>", normal_style),
                Paragraph("<b>Unité</b>", normal_style),
                Paragraph("<b>P.U. HT</b>", normal_style),
                Paragraph("<b>TVA</b>", normal_style),
                Paragraph("<b>Total HT</b>", normal_style)
            ]
        ]
        
        if items:
            for item in items:
                desc = f"<b>{item.get('title', '')}</b>"
                if item.get('reference'):
                    desc = f"<font color='#64748b'>[{item.get('reference')}]</font> " + desc
                if item.get('description'):
                    desc += f"<br/><font size=8 color='#475569'>{item.get('description')}</font>"
                
                qty = float(item.get('quantity', 1.0))
                unit = item.get('unit', 'u')
                pu_ht = float(item.get('unit_price_ht', 0.0))
                vat = float(item.get('vat_rate', 10.0))
                line_total_ht = round(qty * pu_ht, 2)
                
                table_rows.append([
                    Paragraph(desc, normal_style),
                    Paragraph(f"{qty:g}", normal_style),
                    Paragraph(unit, normal_style),
                    Paragraph(f"{pu_ht:.2f} €", normal_style),
                    Paragraph(f"{vat:g}%", normal_style),
                    Paragraph(f"{line_total_ht:.2f} €", normal_style)
                ])
        else:
            total_ht_default = float(quote_data.get('total_ht', 0.0))
            table_rows.append([
                Paragraph(f"<b>Forfait Travaux de plomberie et fournitures</b><br/><font size=8 color='#64748b'>Prestations conformes au descriptif convenu</font>", normal_style),
                Paragraph("1", normal_style),
                Paragraph("forfait", normal_style),
                Paragraph(f"{total_ht_default:.2f} €", normal_style),
                Paragraph("10%", normal_style),
                Paragraph(f"{total_ht_default:.2f} €", normal_style)
            ])
            
        items_table = Table(table_rows, colWidths=[85 * mm, 14 * mm, 16 * mm, 22 * mm, 15 * mm, 28 * mm])
        items_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1e3a8a")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ]))
        elements.append(items_table)
        elements.append(Spacer(1, 10))
        
        # Totaux financiers
        tot_ht = float(quote_data.get('total_ht', 0.0))
        tot_tva = float(quote_data.get('total_tva', 0.0))
        tot_ttc = float(quote_data.get('total_ttc', 0.0))
        
        totals_data = [
            [Paragraph("<b>TOTAL MONTANT HT</b>", normal_style), Paragraph(f"<b>{tot_ht:.2f} €</b>", normal_style)],
            [Paragraph("TVA Collectée", normal_style), Paragraph(f"{tot_tva:.2f} €", normal_style)],
            [Paragraph("<font size=11 color='#1e3a8a'><b>NET À PAYER TTC</b></font>", normal_style), Paragraph(f"<font size=11 color='#1e3a8a'><b>{tot_ttc:.2f} €</b></font>", normal_style)],
            [Paragraph("Acompte à la commande (30%)", normal_style), Paragraph(f"{tot_ttc * 0.30:.2f} €", normal_style)],
        ]
        totals_table = Table(totals_data, colWidths=[45 * mm, 35 * mm])
        totals_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#1e3a8a")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
            ('PADDING', (0,0), (-1,-1), 4),
        ]))
        
        # Aligner les totaux a droite
        totals_wrapper = Table([[Paragraph("", normal_style), totals_table]], colWidths=[100 * mm, 80 * mm])
        totals_wrapper.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP')]))
        elements.append(totals_wrapper)
        elements.append(Spacer(1, 15))
        
        # Bloc Signature & Bon pour accord (Art. 1128 Code civil)
        signed_at = quote_data.get('signed_at')
        sig_text = "<font color='green'><b>DEVIS SIGNÉ ÉLECTRONIQUEMENT</b></font><br/>Signé le: " + str(signed_at) if signed_at else "Mention manuscrite 'Bon pour accord et exécution des travaux'<br/>Date et signature du client :"
        
        sig_data = [
            [
                Paragraph("<b>Conditions de règlement :</b><br/><font size=7>Acompte de 30% au démarrage, solde à réception de chantier.<br/>Garantie décennale SMABTP n° 458921/001 - Couverture nationale.</font>", normal_style),
                Paragraph(f"<b>Cadre réservé au Client :</b><br/><font size=8>{sig_text}</font><br/><br/><br/>", normal_style)
            ]
        ]
        sig_table = Table(sig_data, colWidths=[95 * mm, 85 * mm])
        sig_table.setStyle(TableStyle([
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#94a3b8")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        elements.append(sig_table)
        
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

    def generate_intervention_report_pdf(self, intervention_data: dict) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
        styles = getSampleStyleSheet()
        elements = []
        
        header_data = [
            [
                Paragraph("<b>MARC PLOMBERIE SARL</b><br/>124 Avenue des Artisans<br/>75011 Paris<br/>SIRET: 894 561 230 00018<br/>Tél: 06 12 34 56 78", styles['Normal']),
                Paragraph("<font size=16 color='#7c3aed'><b>FICHE D'INTERVENTION</b></font><br/><b>Rapport de Fin de Chantier</b><br/>Date: " + str(intervention_data.get('scheduled_date', '')) + "<br/>Réf: INT-" + str(intervention_data.get('id', ''))[:8].upper(), styles['Normal'])
            ]
        ]
        header_table = Table(header_data, colWidths=[90 * mm, 90 * mm])
        elements.append(header_table)
        elements.append(Spacer(1, 10))
        
        client_data = [
            [Paragraph("<b>INFORMATIONS CLIENT</b>", styles['Heading4']), Paragraph("<b>DÉTAILS INTERVENTION</b>", styles['Heading4'])],
            [
                Paragraph(f"<b>Client:</b> {intervention_data.get('client_name')}<br/><b>Tél:</b> {intervention_data.get('client_phone')}<br/><b>Adresse:</b> {intervention_data.get('address')}", styles['Normal']),
                Paragraph(f"<b>Type:</b> {intervention_data.get('intervention_type')}<br/><b>Objet:</b> {intervention_data.get('title')}<br/><b>Statut:</b> <font color='green'><b>RÉALISÉ</b></font>", styles['Normal'])
            ]
        ]
        elements.append(Table(client_data, colWidths=[90 * mm, 90 * mm]))
        elements.append(Spacer(1, 15))
        
        summary = intervention_data.get('summary') or intervention_data.get('notes') or "Travaux exécutés conformément aux règles de l'art."
        elements.append(Table([[Paragraph("<b>COMPTE-RENDU TECHNIQUE</b>", styles['Heading4'])], [Paragraph(summary, styles['Normal'])]], colWidths=[180 * mm]))
        elements.append(Spacer(1, 20))
        
        sig_data = [
            [Paragraph("<b>L'Artisan</b><br/><br/><br/><i>Marc Plomberie</i>", styles['Normal']), Paragraph("<b>Le Client (Bon pour réception)</b><br/><br/><br/><i>Signature</i>", styles['Normal'])]
        ]
        elements.append(Table(sig_data, colWidths=[90 * mm, 90 * mm]))
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

def generate_french_invoice_pdf(invoice_data: dict) -> bytes:
    generator = PDFGenerator()
    return generator.generate_quote_pdf(invoice_data)
'''
with open(pdf_gen_path, "w", encoding="utf-8") as f:
    f.write(pdf_generator_complete_code)
print("   -> Moteur PDF A4 mis a niveau.")

# 3. Mise a jour du Router API Quotes pour gerer la creation structuree et le PDF complet
print("3/4 - Mise a jour de app/routers/quotes.py...")
quotes_router_path = os.path.join("app", "routers", "quotes.py")
quotes_router_code = '''import io
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional
from pydantic import BaseModel
from app.database import get_db
from app.services.pdf_generator import PDFGenerator

router = APIRouter(prefix="/quotes", tags=["Quotes"])

class QuoteItemInput(BaseModel):
    reference: Optional[str] = ""
    title: str
    description: Optional[str] = ""
    unit: str = "u"
    quantity: float = 1.0
    unit_price_ht: float
    vat_rate: float = 10.0
    cost_ht: float = 0.0

class CreateStructuredQuote(BaseModel):
    client_id: Optional[str] = None
    client_name: str
    client_address: Optional[str] = ""
    items: List[QuoteItemInput]

@router.get("/")
def get_quotes(tenant_id: str = Query(...), db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT id, tenant_id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, status, signed_at, items, created_at
        FROM quotes 
        WHERE tenant_id = :t
        ORDER BY created_at DESC
    """), {"t": tenant_id}).fetchall()
    
    result = []
    for r in rows:
        result.append({
            "id": str(r.id),
            "tenant_id": str(r.tenant_id),
            "client_id": str(r.client_id) if r.client_id else None,
            "client_name": r.client_name,
            "quote_number": r.quote_number,
            "total_ht": float(r.total_ht or 0),
            "total_tva": float(r.total_tva or 0),
            "total_ttc": float(r.total_ttc or 0),
            "status": r.status,
            "signed_at": str(r.signed_at) if r.signed_at else None,
            "items": r.items if r.items else [],
            "created_at": str(r.created_at) if r.created_at else None
        })
    return result

@router.post("/")
def create_quote(data: CreateStructuredQuote, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    if not data.items:
        raise HTTPException(status_code=400, detail="Le devis doit comporter au moins une ligne")
    
    # Calcul des montants
    total_ht = sum(item.quantity * item.unit_price_ht for item in data.items)
    total_tva = sum(item.quantity * item.unit_price_ht * (item.vat_rate / 100.0) for item in data.items)
    total_ttc = total_ht + total_tva
    
    # Trouver le numero de devis suivant
    count = db.execute(text("SELECT count(*) FROM quotes WHERE tenant_id = :t"), {"t": tenant_id}).scalar()
    quote_number = f"DEV-2025-{count + 1:03d}"
    
    # Serialisation des items
    items_json = [item.dict() for item in data.items]
    
    query = text("""
        INSERT INTO quotes (tenant_id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, status, items)
        VALUES (:t, :cid, :cname, :num, :tht, :ttva, :tttc, 'draft', :items::jsonb)
        RETURNING id
    """)
    res = db.execute(query, {
        "t": tenant_id,
        "cid": data.client_id,
        "cname": data.client_name,
        "num": quote_number,
        "tht": round(total_ht, 2),
        "ttva": round(total_tva, 2),
        "tttc": round(total_ttc, 2),
        "items": json.dumps(items_json)
    }).fetchone()
    db.commit()
    
    return {
        "status": "success",
        "quote_id": str(res.id),
        "quote_number": quote_number,
        "total_ttc": round(total_ttc, 2)
    }

@router.get("/{quote_id}/pdf")
def get_quote_pdf(quote_id: str, db: Session = Depends(get_db)):
    row = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Devis introuvable")
    
    data = {
        "id": str(row.id),
        "client_name": row.client_name,
        "quote_number": row.quote_number,
        "total_ht": float(row.total_ht or 0),
        "total_tva": float(row.total_tva or 0),
        "total_ttc": float(row.total_ttc or 0),
        "status": row.status,
        "signed_at": str(row.signed_at) if hasattr(row, 'signed_at') and row.signed_at else None,
        "items": row.items if hasattr(row, 'items') and row.items else []
    }
    
    gen = PDFGenerator()
    pdf_bytes = gen.generate_quote_pdf(data)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename={row.quote_number}.pdf"}
    )

@router.post("/{quote_id}/sign")
def sign_quote(quote_id: str, db: Session = Depends(get_db)):
    db.execute(text("""
        UPDATE quotes 
        SET status = 'accepted', signed_at = timezone('utc'::text, now())
        WHERE id = :id
    """), {"id": quote_id})
    db.commit()
    return {"status": "success", "message": "Devis signé avec succès"}

@router.post("/{quote_id}/convert-to-invoice")
def convert_to_invoice(quote_id: str, db: Session = Depends(get_db)):
    q = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).fetchone()
    if not q:
        raise HTTPException(status_code=404, detail="Devis introuvable")
        
    count = db.execute(text("SELECT count(*) FROM invoices WHERE tenant_id = :t"), {"t": q.tenant_id}).scalar()
    inv_num = f"FAC-SOLDE-2025-{count + 1:03d}"
    
    db.execute(text("""
        INSERT INTO invoices (
            tenant_id, client_id, client_name, number, invoice_number,
            total_ht, total_tva, total_ttc,
            amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
            vat_rate, status, issue_date, due_date, items
        ) VALUES (
            :t, :cid, :cname, :num, :num,
            :tht, :ttva, :tttc,
            :ht_cents, :ttc_cents, :vat_cents, :due_cents, 0,
            10.0, 'draft', CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days', :items::jsonb
        )
    """), {
        "t": q.tenant_id,
        "cid": q.client_id,
        "cname": q.client_name,
        "num": inv_num,
        "tht": q.total_ht,
        "ttva": q.total_tva,
        "tttc": q.total_ttc,
        "ht_cents": int(float(q.total_ht) * 100),
        "ttc_cents": int(float(q.total_ttc) * 100),
        "vat_cents": int(float(q.total_tva) * 100),
        "due_cents": int(float(q.total_ttc) * 100),
        "items": json.dumps(q.items if hasattr(q, 'items') and q.items else [])
    })
    
    db.execute(text("UPDATE quotes SET status = 'invoiced' WHERE id = :id"), {"id": quote_id})
    db.commit()
    return {"status": "success", "invoice_number": inv_num}

@router.post("/{quote_id}/generate-deposit")
def generate_deposit(quote_id: str, db: Session = Depends(get_db)):
    q = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).fetchone()
    if not q:
        raise HTTPException(status_code=404, detail="Devis introuvable")
        
    deposit_ht = round(float(q.total_ht) * 0.30, 2)
    deposit_tva = round(float(q.total_tva) * 0.30, 2)
    deposit_ttc = round(float(q.total_ttc) * 0.30, 2)
    
    count = db.execute(text("SELECT count(*) FROM invoices WHERE tenant_id = :t"), {"t": q.tenant_id}).scalar()
    inv_num = f"FAC-AC30-2025-{count + 1:03d}"
    
    deposit_items = [{
        "title": f"Acompte de 30% sur devis {q.quote_number}",
        "quantity": 1,
        "unit": "forfait",
        "unit_price_ht": deposit_ht,
        "vat_rate": 10.0
    }]
    
    db.execute(text("""
        INSERT INTO invoices (
            tenant_id, client_id, client_name, number, invoice_number,
            total_ht, total_tva, total_ttc,
            amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
            vat_rate, status, issue_date, due_date, items
        ) VALUES (
            :t, :cid, :cname, :num, :num,
            :tht, :ttva, :tttc,
            :ht_cents, :ttc_cents, :vat_cents, :due_cents, 0,
            10.0, 'sent', CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days', :items::jsonb
        )
    """), {
        "t": q.tenant_id,
        "cid": q.client_id,
        "cname": q.client_name,
        "num": inv_num,
        "tht": deposit_ht,
        "ttva": deposit_tva,
        "tttc": deposit_ttc,
        "ht_cents": int(deposit_ht * 100),
        "ttc_cents": int(deposit_ttc * 100),
        "vat_cents": int(deposit_tva * 100),
        "due_cents": int(deposit_ttc * 100),
        "items": json.dumps(deposit_items)
    })
    
    db.execute(text("UPDATE quotes SET status = 'deposit_invoiced' WHERE id = :id"), {"id": quote_id})
    db.commit()
    return {"status": "success", "invoice_number": inv_num, "amount_ttc": deposit_ttc}
'''
with open(quotes_router_path, "w", encoding="utf-8") as f:
    f.write(quotes_router_code)
print("   -> Routeur quotes.py structure pret.")

# 4. Mise a jour du composant QuotesTable.tsx avec le Createur de Devis Connecte au Catalogue
print("4/4 - Deploiement du Generateur de Devis Express dans QuotesTable.tsx...")
frontend_dir = os.path.join("..", "frontend", "src", "components")
if not os.path.exists(frontend_dir): frontend_dir = os.path.join("frontend", "src", "components")

quotes_table_code = '''"use client";
import React, { useState, useEffect } from 'react';

interface QuoteItem {
    reference?: string;
    title: string;
    description?: string;
    unit: string;
    quantity: number;
    unit_price_ht: number;
    vat_rate: number;
    cost_ht?: number;
}

interface Quote {
    id: string;
    client_name: string;
    quote_number: string;
    total_ht: number;
    total_tva: number;
    total_ttc: number;
    status: string;
    signed_at?: string;
    items?: QuoteItem[];
}

interface CatalogItem {
    id: string;
    category: string;
    reference: string;
    title: string;
    description: string;
    unit: string;
    price_ht: number;
    cost_ht: number;
    vat_rate: number;
}

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function QuotesTable() {
    const [quotes, setQuotes] = useState<Quote[]>([]);
    const [catalog, setCatalog] = useState<CatalogItem[]>([]);
    const [loading, setLoading] = useState(true);
    
    // Modal Signature
    const [signModalOpen, setSignModalOpen] = useState(false);
    const [selectedQuote, setSelectedQuote] = useState<Quote | null>(null);
    const [clientSignedName, setClientSignedName] = useState("");
    const [signing, setSigning] = useState(false);

    // Modal Nouveau Devis Express
    const [createModalOpen, setCreateModalOpen] = useState(false);
    const [clientName, setClientName] = useState("");
    const [clientAddress, setClientAddress] = useState("");
    const [quoteItems, setQuoteItems] = useState<QuoteItem[]>([]);
    const [creating, setCreating] = useState(false);

    const fetchQuotes = async () => {
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/quotes/?tenant_id=${TENANT_ID}`);
            if (res.ok) setQuotes(await res.json());
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    const fetchCatalog = async () => {
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/catalog/?tenant_id=${TENANT_ID}`);
            if (res.ok) setCatalog(await res.json());
        } catch (e) {
            console.error(e);
        }
    };

    useEffect(() => {
        fetchQuotes();
        fetchCatalog();
    }, []);

    // Ajouter un article du catalogue dans le devis
    const addItemFromCatalog = (catItem: CatalogItem) => {
        setQuoteItems(prev => [
            ...prev,
            {
                reference: catItem.reference,
                title: catItem.title,
                description: catItem.description,
                unit: catItem.unit,
                quantity: 1,
                unit_price_ht: catItem.price_ht,
                cost_ht: catItem.cost_ht,
                vat_rate: catItem.vat_rate
            }
        ]);
    };

    // Calculs en temps reel pour le nouveau devis
    const totalHt = quoteItems.reduce((acc, it) => acc + (it.quantity * it.unit_price_ht), 0);
    const totalTva = quoteItems.reduce((acc, it) => acc + (it.quantity * it.unit_price_ht * (it.vat_rate / 100)), 0);
    const totalTtc = totalHt + totalTva;
    const totalCostHt = quoteItems.reduce((acc, it) => acc + (it.quantity * (it.cost_ht || 0)), 0);
    const estimatedMarginEuro = totalHt - totalCostHt;
    const estimatedMarginRate = totalHt > 0 ? Math.round((estimatedMarginEuro / totalHt) * 100) : 0;

    const handleCreateQuote = async (e: React.FormEvent) => {
        e.preventDefault();
        if (quoteItems.length === 0) {
            alert("Veuillez ajouter au moins une prestation au devis.");
            return;
        }
        setCreating(true);
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/quotes/?tenant_id=${TENANT_ID}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    client_name: clientName,
                    client_address: clientAddress,
                    items: quoteItems
                })
            });
            if (res.ok) {
                setCreateModalOpen(false);
                setClientName("");
                setClientAddress("");
                setQuoteItems([]);
                fetchQuotes();
            }
        } catch (err) {
            console.error(err);
        } finally {
            setCreating(false);
        }
    };

    const handleSign = async () => {
        if (!selectedQuote) return;
        setSigning(true);
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/quotes/${selectedQuote.id}/sign`, { method: "POST" });
            if (res.ok) {
                setSignModalOpen(false);
                fetchQuotes();
            }
        } catch (e) {
            console.error(e);
        } finally {
            setSigning(false);
        }
    };

    const handleGenerateDeposit = async (quoteId: string) => {
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/quotes/${quoteId}/generate-deposit`, { method: "POST" });
            if (res.ok) {
                const data = await res.json();
                alert(`Facture d'acompte 30% générée : ${data.invoice_number} (${data.amount_ttc} €)`);
                fetchQuotes();
            }
        } catch (e) { console.error(e); }
    };

    const handleConvertFinal = async (quoteId: string) => {
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/quotes/${quoteId}/convert-to-invoice`, { method: "POST" });
            if (res.ok) {
                const data = await res.json();
                alert(`Facture de solde générée : ${data.invoice_number}`);
                fetchQuotes();
            }
        } catch (e) { console.error(e); }
    };

    return (
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden mb-8">
            <div className="p-6 bg-slate-900 text-white flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <h2 className="text-xl font-bold tracking-tight">Devis & Chiffrages Chantiers</h2>
                    <p className="text-xs text-slate-400 mt-1">
                        Édition rapide, signature tactile sur chantier et facturation d'acompte 30% en 1 clic.
                    </p>
                </div>
                <button
                    onClick={() => setCreateModalOpen(true)}
                    className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold px-4 py-2.5 rounded-lg shadow-sm transition-colors"
                >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />
                    </svg>
                    Nouveau Devis Express (Catalogue)
                </button>
            </div>

            <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                    <thead>
                        <tr className="bg-slate-100/70 border-b border-slate-200 text-slate-600 text-xs font-semibold uppercase tracking-wider">
                            <th className="py-3 px-4">N° Devis</th>
                            <th className="py-3 px-4">Client</th>
                            <th className="py-3 px-4 text-right">Montant HT</th>
                            <th className="py-3 px-4 text-right">Montant TTC</th>
                            <th className="py-3 px-4 text-center">Statut</th>
                            <th className="py-3 px-4 text-right">Actions Terrain</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 text-xs">
                        {loading ? (
                            <tr><td colSpan={6} className="py-8 text-center text-slate-500">Chargement des devis...</td></tr>
                        ) : quotes.length === 0 ? (
                            <tr><td colSpan={6} className="py-8 text-center text-slate-500">Aucun devis enregistré.</td></tr>
                        ) : (
                            quotes.map(q => (
                                <tr key={q.id} className="hover:bg-slate-50 transition-colors">
                                    <td className="py-3 px-4 font-mono font-bold text-slate-900">{q.quote_number}</td>
                                    <td className="py-3 px-4 font-semibold text-slate-800">{q.client_name}</td>
                                    <td className="py-3 px-4 text-right font-medium text-slate-600">{q.total_ht.toFixed(2)} €</td>
                                    <td className="py-3 px-4 text-right font-black text-slate-900">{q.total_ttc.toFixed(2)} €</td>
                                    <td className="py-3 px-4 text-center">
                                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                                            q.status === 'accepted' ? 'bg-emerald-100 text-emerald-800' :
                                            q.status === 'deposit_invoiced' ? 'bg-indigo-100 text-indigo-800' :
                                            q.status === 'invoiced' ? 'bg-purple-100 text-purple-800' :
                                            'bg-amber-100 text-amber-800'
                                        }`}>
                                            {q.status === 'accepted' ? 'Signé / Validé' :
                                             q.status === 'deposit_invoiced' ? 'Acompte 30% Émis' :
                                             q.status === 'invoiced' ? 'Facturé Solde' : 'En Attente'}
                                        </span>
                                    </td>
                                    <td className="py-3 px-4 text-right space-x-1.5">
                                        <a
                                            href={`http://127.0.0.1:8000/api/v1/quotes/${q.id}/pdf`}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="inline-block px-2.5 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded"
                                            title="Télécharger PDF"
                                        >
                                            PDF
                                        </a>

                                        {q.status === 'draft' && (
                                            <button
                                                onClick={() => { setSelectedQuote(q); setSignModalOpen(true); }}
                                                className="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold rounded shadow-sm"
                                            >
                                                Signer (Client)
                                            </button>
                                        )}

                                        {q.status === 'accepted' && (
                                            <button
                                                onClick={() => handleGenerateDeposit(q.id)}
                                                className="px-2.5 py-1 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded shadow-sm"
                                            >
                                                + Acompte 30%
                                            </button>
                                        )}

                                        {(q.status === 'accepted' || q.status === 'deposit_invoiced') && (
                                            <button
                                                onClick={() => handleConvertFinal(q.id)}
                                                className="px-2.5 py-1 bg-purple-600 hover:bg-purple-700 text-white font-semibold rounded shadow-sm"
                                            >
                                                Facturer Solde
                                            </button>
                                        )}
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>

            {/* MODAL CRÉATEUR DE DEVIS EXPRESS CONNECTÉ AU CATALOGUE */}
            {createModalOpen && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
                    <div className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full overflow-hidden border border-slate-200 my-8 animate-in fade-in zoom-in duration-150">
                        <div className="p-5 bg-slate-900 text-white flex justify-between items-center">
                            <div>
                                <h3 className="font-bold text-base">Nouveau Devis Express - Marc Plomberie</h3>
                                <p className="text-xs text-slate-400">Ajoutez des prestations depuis votre catalogue et contrôlez votre marge nette en direct.</p>
                            </div>
                            <button onClick={() => setCreateModalOpen(false)} className="text-slate-400 hover:text-white text-2xl font-bold">×</button>
                        </div>

                        <form onSubmit={handleCreateQuote} className="p-6 space-y-6">
                            {/* Coordonnées Client */}
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-xs font-bold text-slate-700 mb-1">Nom / Société du Client *</label>
                                    <input
                                        type="text"
                                        required
                                        placeholder="Ex: Madame Sophie Martin"
                                        value={clientName}
                                        onChange={(e) => setClientName(e.target.value)}
                                        className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 font-medium"
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs font-bold text-slate-700 mb-1">Adresse d'intervention du chantier</label>
                                    <input
                                        type="text"
                                        placeholder="Ex: 14 Rue de la Pompe, 75016 Paris"
                                        value={clientAddress}
                                        onChange={(e) => setClientAddress(e.target.value)}
                                        className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500"
                                    />
                                </div>
                            </div>

                            {/* Sélecteur Rapide depuis le Catalogue */}
                            <div>
                                <label className="block text-xs font-bold text-slate-700 mb-2">1-Clic Catalogue : Ajouter une prestation type</label>
                                <div className="flex flex-wrap gap-2 max-h-36 overflow-y-auto p-2 bg-slate-50 border rounded-xl">
                                    {catalog.map(cat => (
                                        <button
                                            type="button"
                                            key={cat.id}
                                            onClick={() => addItemFromCatalog(cat)}
                                            className="px-3 py-1.5 bg-white border border-slate-300 hover:border-blue-500 hover:bg-blue-50 rounded-lg text-xs font-semibold text-slate-800 transition-colors shadow-2xs flex items-center gap-1.5"
                                        >
                                            <span className="text-blue-600 font-bold">+</span>
                                            <span>{cat.title}</span>
                                            <span className="text-slate-500 font-normal">({cat.price_ht}€ HT)</span>
                                        </button>
                                    ))}
                                </div>
                            </div>

                            {/* Lignes du Devis */}
                            <div>
                                <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider mb-2">Lignes de prestation sélectionnées ({quoteItems.length})</h4>
                                {quoteItems.length === 0 ? (
                                    <div className="p-8 text-center border-2 border-dashed border-slate-200 rounded-xl text-xs text-slate-400">
                                        Cliquez sur les boutons du catalogue ci-dessus pour composer votre devis.
                                    </div>
                                ) : (
                                    <div className="space-y-2 max-h-56 overflow-y-auto">
                                        {quoteItems.map((item, idx) => (
                                            <div key={idx} className="flex items-center gap-2 p-2 bg-slate-50 border rounded-lg text-xs">
                                                <div className="flex-1 font-semibold text-slate-900">{item.title}</div>
                                                <div className="w-16">
                                                    <input
                                                        type="number"
                                                        min="0.5"
                                                        step="0.5"
                                                        value={item.quantity}
                                                        onChange={(e) => {
                                                            const newItems = [...quoteItems];
                                                            newItems[idx].quantity = parseFloat(e.target.value) || 1;
                                                            setQuoteItems(newItems);
                                                        }}
                                                        className="w-full px-2 py-1 border rounded bg-white text-center font-bold"
                                                    />
                                                </div>
                                                <div className="w-12 text-slate-500 text-center">{item.unit}</div>
                                                <div className="w-20 text-right font-bold text-slate-900">
                                                    {(item.quantity * item.unit_price_ht).toFixed(2)} €
                                                </div>
                                                <button
                                                    type="button"
                                                    onClick={() => setQuoteItems(quoteItems.filter((_, i) => i !== idx))}
                                                    className="text-red-500 hover:text-red-700 px-2 font-bold"
                                                >
                                                    ✕
                                                </button>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>

                            {/* Diagnostic Financier & Marge Directe */}
                            <div className="bg-slate-900 text-white p-4 rounded-xl flex flex-col md:flex-row justify-between items-center gap-4">
                                <div className="flex gap-6">
                                    <div>
                                        <div className="text-[10px] text-slate-400 uppercase font-semibold">Total HT</div>
                                        <div className="text-base font-bold">{totalHt.toFixed(2)} €</div>
                                    </div>
                                    <div>
                                        <div className="text-[10px] text-slate-400 uppercase font-semibold">Total TTC</div>
                                        <div className="text-lg font-black text-blue-400">{totalTtc.toFixed(2)} €</div>
                                    </div>
                                </div>

                                <div className="flex items-center gap-3 bg-slate-800/80 px-4 py-2 rounded-lg border border-slate-700">
                                    <div className="text-right">
                                        <div className="text-[10px] text-slate-400 uppercase font-semibold">Bénéfice Prévisionnel</div>
                                        <div className="text-sm font-bold text-emerald-400">+{estimatedMarginEuro.toFixed(2)} €</div>
                                    </div>
                                    <div className={`px-2.5 py-1 rounded text-xs font-black ${
                                        estimatedMarginRate >= 50 ? 'bg-emerald-500 text-slate-950' : 'bg-amber-500 text-slate-950'
                                    }`}>
                                        {estimatedMarginRate}% Marge
                                    </div>
                                </div>
                            </div>

                            {/* Actions */}
                            <div className="flex justify-end gap-3 pt-2 border-t">
                                <button
                                    type="button"
                                    onClick={() => setCreateModalOpen(false)}
                                    className="px-4 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-lg font-semibold"
                                >
                                    Annuler
                                </button>
                                <button
                                    type="submit"
                                    disabled={creating}
                                    className="px-6 py-2 text-xs bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-lg shadow-sm transition-colors"
                                >
                                    {creating ? "Génération du Devis..." : "Créer le Devis & Générer PDF"}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {/* MODAL SIGNATURE SUR VERRE */}
            {signModalOpen && selectedQuote && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
                    <div className="bg-white rounded-xl shadow-2xl max-w-md w-full p-6 text-center border border-slate-200 animate-in fade-in zoom-in duration-150">
                        <h3 className="text-lg font-bold text-slate-900 mb-1">Signature du Devis {selectedQuote.quote_number}</h3>
                        <p className="text-xs text-slate-500 mb-4">Montant: <b>{selectedQuote.total_ttc.toFixed(2)} € TTC</b></p>
                        
                        <div className="border-2 border-dashed border-slate-300 rounded-xl p-8 mb-4 bg-slate-50 flex flex-col items-center justify-center">
                            <span className="text-slate-400 text-xs italic mb-2">Zone d'émargement client tactile</span>
                            <div className="w-48 h-12 border-b-2 border-slate-400 flex items-end justify-center pb-1">
                                <span className="font-serif italic text-blue-800 text-lg">{clientSignedName || "Signez ici"}</span>
                            </div>
                        </div>

                        <input
                            type="text"
                            placeholder="Nom du signataire (ex: M. Martin)"
                            value={clientSignedName}
                            onChange={(e) => setClientSignedName(e.target.value)}
                            className="w-full px-3 py-2 text-xs border rounded-lg mb-4 text-center font-bold"
                        />

                        <div className="flex gap-2">
                            <button
                                onClick={() => setSignModalOpen(false)}
                                className="flex-1 py-2 text-xs text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg font-semibold"
                            >
                                Annuler
                            </button>
                            <button
                                onClick={handleSign}
                                disabled={signing || !clientSignedName}
                                className="flex-1 py-2 text-xs bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-lg shadow-sm disabled:opacity-50"
                            >
                                {signing ? "Validation..." : "Valider le 'Bon pour accord'"}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
'''
with open(os.path.join(frontend_dir, "QuotesTable.tsx"), "w", encoding="utf-8") as f:
    f.write(quotes_table_code)
print("   -> QuotesTable.tsx mis a jour avec le Generateur Express.")

print("\n🚀 TOUT EST PRET : Le Generateur de Devis Express BTP est installe et operationnel !")
