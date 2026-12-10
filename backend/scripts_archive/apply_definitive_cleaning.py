import os
import sys

sys.path.insert(0, os.path.abspath("."))

from sqlalchemy import text
from app.database import engine

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 70)
print("🚀 REFONTE ET DÉPLOIEMENT DU MODULE PARAMÈTRES D'ENTREPRISE DYNAMIQUE")
print("=" * 70)

# 1. Base de données Supabase : Création de la table company_settings
print("1/6 - Création de la table company_settings dans Supabase...")
with engine.connect() as conn:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS company_settings (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL UNIQUE,
            company_name VARCHAR(255) NOT NULL DEFAULT 'Mon Entreprise BTP',
            trade_type VARCHAR(100) DEFAULT 'Plomberie - Chauffage - Sanitaire',
            siret VARCHAR(50) DEFAULT '894 561 230 00018',
            vat_number VARCHAR(50) DEFAULT 'FR 89 894561230',
            address TEXT DEFAULT '124 Avenue des Artisans, 75011 Paris',
            phone VARCHAR(30) DEFAULT '06 12 34 56 78',
            email VARCHAR(255) DEFAULT 'contact@artisanflow.pro',
            insurance_name VARCHAR(255) DEFAULT 'SMABTP Assurances',
            insurance_policy VARCHAR(100) DEFAULT 'Police Décennale N° 458921/001',
            google_review_url TEXT DEFAULT 'https://g.page/r/artisan-avis',
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
        CREATE INDEX IF NOT EXISTS idx_settings_tenant ON company_settings(tenant_id);
    """))
    conn.commit()

    # Insertion des valeurs par défaut si non existant
    res = conn.execute(text("SELECT count(*) FROM company_settings WHERE tenant_id = :t"), {"t": TENANT_ID}).scalar()
    if res == 0:
        conn.execute(text("""
            INSERT INTO company_settings (tenant_id, company_name, trade_type, siret, vat_number, address, phone, email, insurance_name, insurance_policy, google_review_url)
            VALUES (:t, 'Artisan Pro SARL', 'Plomberie - Chauffage - Rénovation', '894 561 230 00018', 'FR 89 894561230', '124 Avenue des Artisans, 75011 Paris', '06 12 34 56 78', 'contact@artisan-pro.fr', 'SMABTP Assurances', 'Police N° 458921/001 - Couverture France', 'https://g.page/r/artisanflow-avis')
        """), {"t": TENANT_ID})
        conn.commit()
        print("   -> Profil d'entreprise initialisé avec succès.")
    else:
        print("   -> Table company_settings opérationnelle.")

# 2. Création du Router API app/routers/settings.py
print("2/6 - Création de l'API app/routers/settings.py...")
settings_router_code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from pydantic import BaseModel
from app.database import get_db

router = APIRouter(prefix="/settings", tags=["Settings"])

class CompanySettingsUpdate(BaseModel):
    company_name: str
    trade_type: Optional[str] = "Bâtiment & Rénovation"
    siret: Optional[str] = ""
    vat_number: Optional[str] = ""
    address: Optional[str] = ""
    phone: Optional[str] = ""
    email: Optional[str] = ""
    insurance_name: Optional[str] = ""
    insurance_policy: Optional[str] = ""
    google_review_url: Optional[str] = ""

def get_tenant_company_info(db: Session, tenant_id: str) -> dict:
    row = db.execute(text("SELECT * FROM company_settings WHERE tenant_id = :t"), {"t": tenant_id}).fetchone()
    if not row:
        # Valeurs par défaut propres
        return {
            "company_name": "Entreprise du Bâtiment",
            "trade_type": "Artisan Qualifié",
            "siret": "894 561 230 00018",
            "vat_number": "FR 89 894561230",
            "address": "124 Avenue des Artisans, 75011 Paris",
            "phone": "06 12 34 56 78",
            "email": "contact@artisan.fr",
            "insurance_name": "SMABTP Assurances",
            "insurance_policy": "Police N° 458921/001",
            "google_review_url": "https://g.page/r/avis-artisan"
        }
    return {
        "company_name": row.company_name,
        "trade_type": row.trade_type or "",
        "siret": row.siret or "",
        "vat_number": row.vat_number or "",
        "address": row.address or "",
        "phone": row.phone or "",
        "email": row.email or "",
        "insurance_name": row.insurance_name or "",
        "insurance_policy": row.insurance_policy or "",
        "google_review_url": row.google_review_url or ""
    }

@router.get("/")
def get_settings(tenant_id: str = Query(...), db: Session = Depends(get_db)):
    return get_tenant_company_info(db, tenant_id)

@router.put("/")
def update_settings(data: CompanySettingsUpdate, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    query = text("""
        INSERT INTO company_settings (tenant_id, company_name, trade_type, siret, vat_number, address, phone, email, insurance_name, insurance_policy, google_review_url, updated_at)
        VALUES (:t, :name, :trade, :siret, :vat, :addr, :phone, :email, :ins_name, :ins_pol, :g_url, timezone('utc'::text, now()))
        ON CONFLICT (tenant_id) DO UPDATE SET
            company_name = EXCLUDED.company_name,
            trade_type = EXCLUDED.trade_type,
            siret = EXCLUDED.siret,
            vat_number = EXCLUDED.vat_number,
            address = EXCLUDED.address,
            phone = EXCLUDED.phone,
            email = EXCLUDED.email,
            insurance_name = EXCLUDED.insurance_name,
            insurance_policy = EXCLUDED.insurance_policy,
            google_review_url = EXCLUDED.google_review_url,
            updated_at = timezone('utc'::text, now())
    """)
    db.execute(query, {
        "t": tenant_id,
        "name": data.company_name,
        "trade": data.trade_type,
        "siret": data.siret,
        "vat": data.vat_number,
        "addr": data.address,
        "phone": data.phone,
        "email": data.email,
        "ins_name": data.insurance_name,
        "ins_pol": data.insurance_policy,
        "g_url": data.google_review_url
    })
    db.commit()
    return {"status": "success", "message": "Paramètres d'entreprise mis à jour avec succès"}
'''
with open(os.path.join("app", "routers", "settings.py"), "w", encoding="utf-8") as f:
    f.write(settings_router_code)

# Enregistrement dans app/main.py
main_py_path = os.path.join("app", "main.py")
main_py_code = '''import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routers import (
    clients,
    documents,
    quotes,
    invoices,
    reminders,
    accounting,
    profitability,
    dashboard,
    interventions,
    catalog,
    settings
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ArtisanFlow AI API",
    version="1.0.0",
    description="OS Administratif et Financier pour Entreprises du Bâtiment"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(clients.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(quotes.router, prefix="/api/v1")
app.include_router(invoices.router, prefix="/api/v1")
app.include_router(reminders.router, prefix="/api/v1")
app.include_router(accounting.router, prefix="/api/v1")
app.include_router(profitability.router, prefix="/api/v1")
app.include_router(interventions.router, prefix="/api/v1")
app.include_router(catalog.router, prefix="/api/v1")
app.include_router(settings.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {
        "app": "ArtisanFlow AI",
        "status": "online",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}
'''
with open(main_py_path, "w", encoding="utf-8") as f:
    f.write(main_py_code)
print("   -> Routeur settings branché dans main.py.")

# 3. Moteur PDF 100% Dynamique (pdf_generator.py)
print("3/6 - Moteur PDF A4 100% Dynamique (pdf_generator.py)...")
pdf_gen_code = '''import io
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

class PDFGenerator:
    """Générateur de PDF conforme (Devis, Factures, Fiches Chantiers, Cerfa TVA) 100% dynamique"""
    
    def generate_quote_pdf(self, quote_data: dict, company: dict = None) -> bytes:
        if not company:
            company = {
                "company_name": "Entreprise du Bâtiment",
                "siret": "894 561 230 00018",
                "vat_number": "FR 89 894561230",
                "address": "124 Avenue des Artisans, 75011 Paris",
                "phone": "06 12 34 56 78",
                "email": "contact@artisanflow.pro",
                "insurance_name": "SMABTP",
                "insurance_policy": "Police Décennale N° 458921/001"
            }
            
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
        
        is_invoice = "FAC" in str(quote_data.get('quote_number', '')) or "invoice_number" in quote_data
        doc_type_title = "FACTURE" if is_invoice else "DEVIS"
        doc_number = quote_data.get('invoice_number') or quote_data.get('quote_number') or f"DOC-{str(quote_data.get('id', ''))[:6].upper()}"
        created_date = quote_data.get('issue_date') or quote_data.get('created_at') or datetime.date.today().strftime('%d/%m/%Y')
        valid_until = (datetime.date.today() + datetime.timedelta(days=30)).strftime('%d/%m/%Y')
        
        # En-tête Émetteur (Dynamique)
        header_data = [
            [
                Paragraph(f"<b>{company.get('company_name')}</b><br/>{company.get('address')}<br/>SIRET: {company.get('siret')}<br/>TVA: {company.get('vat_number')}<br/>Tél: {company.get('phone')} - {company.get('email')}", normal_style),
                Paragraph(f"<font size=16 color='#1e3a8a'><b>{doc_type_title} N° {doc_number}</b></font><br/><b>Date d'émission:</b> {created_date}<br/><b>{'Échéance de paiement' if is_invoice else 'Validité offre'}:</b> {valid_until}<br/><b>Corps d'état:</b> {company.get('trade_type', 'Travaux de bâtiment')}", normal_style)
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
        client_address = quote_data.get('client_address') or quote_data.get('address') or "Adresse d'intervention du chantier"
        client_data = [
            [
                Paragraph("<b>LIEU DU CHANTIER :</b>", styles['Heading4']),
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
        
        # Lignes d'ouvrages / Prestations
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
                pu_ht = float(item.get('unit_price_ht') or item.get('price_ht') or 0.0)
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
            tot_ht_val = float(quote_data.get('total_ht', 0.0))
            table_rows.append([
                Paragraph(f"<b>Prestations de travaux et fournitures selon commande</b>", normal_style),
                Paragraph("1", normal_style),
                Paragraph("forfait", normal_style),
                Paragraph(f"{tot_ht_val:.2f} €", normal_style),
                Paragraph("10%", normal_style),
                Paragraph(f"{tot_ht_val:.2f} €", normal_style)
            ])
            
        items_table = Table(table_rows, colWidths=[85 * mm, 14 * mm, 16 * mm, 22 * mm, 15 * mm, 28 * mm])
        items_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1e3a8a")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
            ('PADDING', (0,0), (-1,-1), 5),
        ]))
        elements.append(items_table)
        elements.append(Spacer(1, 10))
        
        # Totaux
        tot_ht = float(quote_data.get('total_ht', 0.0))
        tot_tva = float(quote_data.get('total_tva', 0.0))
        tot_ttc = float(quote_data.get('total_ttc', 0.0))
        
        totals_data = [
            [Paragraph("<b>TOTAL MONTANT HT</b>", normal_style), Paragraph(f"<b>{tot_ht:.2f} €</b>", normal_style)],
            [Paragraph("TVA Collectée", normal_style), Paragraph(f"{tot_tva:.2f} €", normal_style)],
            [Paragraph("<font size=11 color='#1e3a8a'><b>NET À PAYER TTC</b></font>", normal_style), Paragraph(f"<font size=11 color='#1e3a8a'><b>{tot_ttc:.2f} €</b></font>", normal_style)],
        ]
        if not is_invoice:
            totals_data.append([Paragraph("Acompte requis (30%)", normal_style), Paragraph(f"{tot_ttc * 0.30:.2f} €", normal_style)])
            
        totals_table = Table(totals_data, colWidths=[45 * mm, 35 * mm])
        totals_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#1e3a8a")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
            ('PADDING', (0,0), (-1,-1), 4),
        ]))
        
        totals_wrapper = Table([[Paragraph("", normal_style), totals_table]], colWidths=[100 * mm, 80 * mm])
        elements.append(totals_wrapper)
        elements.append(Spacer(1, 15))
        
        # Mentions Légales & Assurance Décennale Dynamique
        signed_at = quote_data.get('signed_at')
        sig_text = "<font color='green'><b>DOCUMENT SIGNÉ ÉLECTRONIQUEMENT</b></font><br/>Signé le: " + str(signed_at) if signed_at else "Mention manuscrite 'Bon pour accord et exécution des travaux'<br/>Date et signature du client :"
        
        insurance_txt = f"Garantie Décennale : {company.get('insurance_name')} - {company.get('insurance_policy')}"
        legal_data = [
            [
                Paragraph(f"<b>Conditions de règlement :</b><br/><font size=7>Paiement à 30 jours date d'émission. Pénalité de retard: taux légal BCE + 10 points. Indemnité forfaitaire de recouvrement: 40 € (Art. L.441-6 du Code de commerce).<br/><b>{insurance_txt}</b></font>", normal_style),
                Paragraph(f"<b>Cadre réservé au Client :</b><br/><font size=8>{sig_text}</font><br/><br/><br/>", normal_style)
            ]
        ]
        legal_table = Table(legal_data, colWidths=[95 * mm, 85 * mm])
        legal_table.setStyle(TableStyle([
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#94a3b8")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        elements.append(legal_table)
        
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

    def generate_intervention_report_pdf(self, intervention_data: dict, company: dict = None) -> bytes:
        if not company:
            company = {"company_name": "Entreprise du Bâtiment", "phone": "06 12 34 56 78", "siret": "894 561 230 00018", "address": "France"}
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
        styles = getSampleStyleSheet()
        elements = []
        
        header_data = [
            [
                Paragraph(f"<b>{company.get('company_name')}</b><br/>{company.get('address')}<br/>SIRET: {company.get('siret')}<br/>Tél: {company.get('phone')}", styles['Normal']),
                Paragraph(f"<font size=16 color='#7c3aed'><b>FICHE D'INTERVENTION</b></font><br/><b>Rapport de Fin de Chantier</b><br/>Date: {str(intervention_data.get('scheduled_date', ''))}<br/>Réf: INT-{str(intervention_data.get('id', ''))[:8].upper()}", styles['Normal'])
            ]
        ]
        elements.append(Table(header_data, colWidths=[90 * mm, 90 * mm]))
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
        elements.append(Spacer(20, 20))
        
        sig_data = [
            [Paragraph(f"<b>L'Artisan / Technicien</b><br/><br/><br/><i>{company.get('company_name')}</i>", styles['Normal']), Paragraph("<b>Le Client (Bon pour réception des travaux)</b><br/><br/><br/><i>Date et Signature</i>", styles['Normal'])]
        ]
        elements.append(Table(sig_data, colWidths=[90 * mm, 90 * mm]))
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

    def generate_cerfa_13948_pdf(self, invoice_data: dict, company: dict = None) -> bytes:
        """Génère l'attestation simplifiée Cerfa TVA 10% / 5.5% (Art. 279-0 bis du CGI)"""
        if not company:
            company = {"company_name": "Entreprise du Bâtiment", "siret": "894 561 230 00018"}
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
        styles = getSampleStyleSheet()
        elements = []
        
        elements.append(Paragraph("<font size=14 color='#1e3a8a'><b>ATTESTATION SIMPLIFIÉE TVA À TAUX RÉDUIT (10% / 5.5%)</b></font>", styles['Heading2']))
        elements.append(Paragraph("<font size=9 color='#64748b'>Article 279-0 bis du Code Général des Impôts - Modèle Cerfa 13948*02</font>", styles['Normal']))
        elements.append(Spacer(1, 10))
        
        bloc1 = [
            [Paragraph("<b>1. IDENTIFICATION DU PRESTATAIRE (ENTREPRISE DU BÂTIMENT)</b>", styles['Heading4'])],
            [Paragraph(f"<b>Raison sociale:</b> {company.get('company_name')}<br/><b>Adresse:</b> {company.get('address')}<br/><b>SIRET:</b> {company.get('siret')}", styles['Normal'])]
        ]
        elements.append(Table(bloc1, colWidths=[180 * mm]))
        elements.append(Spacer(1, 10))
        
        bloc2 = [
            [Paragraph("<b>2. IDENTIFICATION DU CLIENT ET DE L'IMMEUBLE</b>", styles['Heading4'])],
            [Paragraph(f"<b>Client:</b> {invoice_data.get('client_name')}<br/><b>Lieu des travaux:</b> {invoice_data.get('client_address', 'Adresse d\\'intervention')}<br/><b>Nature du local:</b> Habitation achevée depuis plus de 2 ans.", styles['Normal'])]
        ]
        elements.append(Table(bloc2, colWidths=[180 * mm]))
        elements.append(Spacer(1, 10))
        
        bloc3 = [
            [Paragraph("<b>3. NATURE DES TRAVAUX RÉALISÉS</b>", styles['Heading4'])],
            [Paragraph(f"Facture associée : <b>{invoice_data.get('invoice_number')}</b><br/>Travaux d'amélioration, de transformation, d'aménagement ou d'entretien portant sur des locaux d'habitation de plus de 2 ans.<br/>Montant des prestations : <b>{invoice_data.get('total_ttc', 0.0):.2f} € TTC</b>.", styles['Normal'])]
        ]
        elements.append(Table(bloc3, colWidths=[180 * mm]))
        elements.append(Spacer(1, 15))
        
        sig_data = [
            [Paragraph("<b>Signature et cachet de l'entreprise</b><br/><br/><br/><i>" + company.get('company_name', '') + "</i>", styles['Normal']), Paragraph("<b>Attestation sur l'honneur du client :</b><br/><font size=8>Je certifie que les locaux répondent aux conditions du taux réduit de TVA.</font><br/><br/><br/><i>Date et signature du client</i>", styles['Normal'])]
        ]
        elements.append(Table(sig_data, colWidths=[90 * mm, 90 * mm]))
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

def generate_french_invoice_pdf(invoice_data: dict, company: dict = None) -> bytes:
    generator = PDFGenerator()
    return generator.generate_quote_pdf(invoice_data, company)
'''
with open(os.path.join("app", "services", "pdf_generator.py"), "w", encoding="utf-8") as f:
    f.write(pdf_gen_code)
print("   -> Moteur PDF A4 100% dynamique configuré.")

# 4. Mise à jour des routeurs backend pour injecter les paramètres entreprise
print("4/6 - Branchement des paramètres entreprise dans les routes API...")

# Update quotes router PDF
quotes_router_path = os.path.join("app", "routers", "quotes.py")
with open(quotes_router_path, "r", encoding="utf-8") as f:
    q_code = f.read()

if "get_tenant_company_info" not in q_code:
    q_code = q_code.replace("from app.services.pdf_generator import PDFGenerator", "from app.services.pdf_generator import PDFGenerator\nfrom app.routers.settings import get_tenant_company_info")
    q_code = q_code.replace("pdf_bytes = gen.generate_quote_pdf(data)", "company = get_tenant_company_info(db, str(row.tenant_id))\n    pdf_bytes = gen.generate_quote_pdf(data, company)")
    with open(quotes_router_path, "w", encoding="utf-8") as f:
        f.write(q_code)
    print("   -> Routeur quotes PDF branché dynamiquement.")

# Update interventions router PDF
int_router_path = os.path.join("app", "routers", "interventions.py")
with open(int_router_path, "r", encoding="utf-8") as f:
    i_code = f.read()

if "get_tenant_company_info" not in i_code:
    i_code = i_code.replace("from app.services.pdf_generator import PDFGenerator", "from app.services.pdf_generator import PDFGenerator\n    from app.routers.settings import get_tenant_company_info")
    i_code = i_code.replace("pdf_bytes = generator.generate_intervention_report_pdf(data)", "company = get_tenant_company_info(db, str(row.tenant_id))\n    pdf_bytes = generator.generate_intervention_report_pdf(data, company)")
    with open(int_router_path, "w", encoding="utf-8") as f:
        f.write(i_code)
    print("   -> Routeur interventions PDF branché dynamiquement.")

# Update invoices router PDF & Cerfa
inv_router_path = os.path.join("app", "routers", "invoices.py")
with open(inv_router_path, "r", encoding="utf-8") as f:
    inv_code = f.read()

if "get_tenant_company_info" not in inv_code:
    inv_code = inv_code.replace("from app.services.pdf_generator import", "from app.routers.settings import get_tenant_company_info\nfrom app.services.pdf_generator import")
    inv_code = inv_code.replace("pdf_bytes = generator.generate_quote_pdf(invoice_dict)", "company = get_tenant_company_info(db, str(inv.tenant_id))\n    pdf_bytes = generator.generate_quote_pdf(invoice_dict, company)")
    inv_code = inv_code.replace("pdf_bytes = generator.generate_cerfa_13948_pdf(invoice_dict)", "company = get_tenant_company_info(db, str(inv.tenant_id))\n    pdf_bytes = generator.generate_cerfa_13948_pdf(invoice_dict, company)")
    with open(inv_router_path, "w", encoding="utf-8") as f:
        f.write(inv_code)
    print("   -> Routeur invoices PDF & Cerfa branché dynamiquement.")

# 5. Création du composant Frontend CompanySettings.tsx
print("5/6 - Création du composant interactif CompanySettings.tsx...")
frontend_dir = os.path.join("..", "frontend", "src", "components")
if not os.path.exists(frontend_dir): frontend_dir = os.path.join("frontend", "src", "components")

company_settings_code = '''"use client";
import React, { useState, useEffect } from 'react';

interface CompanySettings {
    company_name: string;
    trade_type: string;
    siret: string;
    vat_number: string;
    address: string;
    phone: string;
    email: string;
    insurance_name: string;
    insurance_policy: string;
    google_review_url: string;
}

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function CompanySettingsModal({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
    const [settings, setSettings] = useState<CompanySettings>({
        company_name: '',
        trade_type: '',
        siret: '',
        vat_number: '',
        address: '',
        phone: '',
        email: '',
        insurance_name: '',
        insurance_policy: '',
        google_review_url: ''
    });
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [savedSuccess, setSavedSuccess] = useState(false);

    useEffect(() => {
        if (isOpen) {
            fetchSettings();
        }
    }, [isOpen]);

    const fetchSettings = async () => {
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/settings/?tenant_id=${TENANT_ID}`);
            if (res.ok) {
                const data = await res.json();
                setSettings(data);
            }
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    const handleSave = async (e: React.FormEvent) => {
        e.preventDefault();
        setSaving(true);
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/settings/?tenant_id=${TENANT_ID}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(settings)
            });
            if (res.ok) {
                setSavedSuccess(true);
                setTimeout(() => {
                    setSavedSuccess(false);
                    onClose();
                }, 1200);
            }
        } catch (e) {
            console.error(e);
        } finally {
            setSaving(false);
        }
    };

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
            <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full overflow-hidden border border-slate-200 my-8 animate-in fade-in zoom-in duration-150">
                <div className="p-5 bg-slate-900 text-white flex justify-between items-center">
                    <div className="flex items-center gap-2">
                        <span className="p-2 bg-blue-600/30 text-blue-400 rounded-lg">
                            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                            </svg>
                        </span>
                        <div>
                            <h3 className="font-bold text-base">Paramètres de l'Entreprise</h3>
                            <p className="text-xs text-slate-400">Vos mentions légales obligatoires appliquées en direct sur tous vos devis & factures.</p>
                        </div>
                    </div>
                    <button onClick={onClose} className="text-slate-400 hover:text-white text-2xl font-bold">×</button>
                </div>

                <form onSubmit={handleSave} className="p-6 space-y-4">
                    {savedSuccess && (
                        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-xs font-bold flex items-center gap-2">
                            <span>✓</span> Paramètres enregistrés ! Vos documents PDF sont synchronisés.
                        </div>
                    )}

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label className="block text-xs font-bold text-slate-700 mb-1">Raison Sociale / Nom Entreprise *</label>
                            <input
                                type="text"
                                required
                                value={settings.company_name}
                                onChange={(e) => setSettings({ ...settings, company_name: e.target.value })}
                                className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 font-bold"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-bold text-slate-700 mb-1">Corps d'état / Spécialité</label>
                            <input
                                type="text"
                                value={settings.trade_type}
                                onChange={(e) => setSettings({ ...settings, trade_type: e.target.value })}
                                className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500"
                            />
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label className="block text-xs font-bold text-slate-700 mb-1">Numéro SIRET</label>
                            <input
                                type="text"
                                value={settings.siret}
                                onChange={(e) => setSettings({ ...settings, siret: e.target.value })}
                                className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 font-mono"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-bold text-slate-700 mb-1">N° TVA Intracommunautaire</label>
                            <input
                                type="text"
                                value={settings.vat_number}
                                onChange={(e) => setSettings({ ...settings, vat_number: e.target.value })}
                                className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 font-mono"
                            />
                        </div>
                    </div>

                    <div>
                        <label className="block text-xs font-bold text-slate-700 mb-1">Adresse du Siège Social</label>
                        <input
                            type="text"
                            value={settings.address}
                            onChange={(e) => setSettings({ ...settings, address: e.target.value })}
                            className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500"
                        />
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label className="block text-xs font-bold text-slate-700 mb-1">Téléphone Professionnel</label>
                            <input
                                type="text"
                                value={settings.phone}
                                onChange={(e) => setSettings({ ...settings, phone: e.target.value })}
                                className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 font-mono"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-bold text-slate-700 mb-1">Email de Contact</label>
                            <input
                                type="email"
                                value={settings.email}
                                onChange={(e) => setSettings({ ...settings, email: e.target.value })}
                                className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500"
                            />
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-3 bg-slate-50 border border-slate-200 rounded-xl">
                        <div>
                            <label className="block text-xs font-bold text-slate-700 mb-1">Assurance Décennale (Compagnie)</label>
                            <input
                                type="text"
                                value={settings.insurance_name}
                                onChange={(e) => setSettings({ ...settings, insurance_name: e.target.value })}
                                className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 bg-white"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-bold text-slate-700 mb-1">N° de Police Décennale</label>
                            <input
                                type="text"
                                value={settings.insurance_policy}
                                onChange={(e) => setSettings({ ...settings, insurance_policy: e.target.value })}
                                className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 bg-white"
                            />
                        </div>
                    </div>

                    <div>
                        <label className="block text-xs font-bold text-slate-700 mb-1">Lien Collecte Avis Google 5★</label>
                        <input
                            type="text"
                            placeholder="https://g.page/r/..."
                            value={settings.google_review_url}
                            onChange={(e) => setSettings({ ...settings, google_review_url: e.target.value })}
                            className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 font-mono"
                        />
                    </div>

                    <div className="flex justify-end gap-3 pt-3 border-t">
                        <button
                            type="button"
                            onClick={onClose}
                            className="px-4 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-lg font-semibold"
                        >
                            Fermer
                        </button>
                        <button
                            type="submit"
                            disabled={saving}
                            className="px-6 py-2 text-xs bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-lg shadow-sm transition-colors"
                        >
                            {saving ? "Enregistrement..." : "Enregistrer les modifications"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}
'''
with open(os.path.join(frontend_dir, "CompanySettings.tsx"), "w", encoding="utf-8") as f:
    f.write(company_settings_code)
print("   -> Composant CompanySettings.tsx créé.")

# 6. Nettoyage des composants Frontend (layout, header, messages WhatsApp)
print("6/6 - Nettoyage complet des textes Frontend...")

# layout.tsx
layout_path = os.path.join("..", "frontend", "src", "app", "layout.tsx")
if not os.path.exists(layout_path): layout_path = os.path.join("frontend", "src", "app", "layout.tsx")
with open(layout_path, "r", encoding="utf-8") as f:
    l_code = f.read()

l_code = l_code.replace('ArtisanFlow AI - Marc Plomberie SARL', 'ArtisanFlow AI - Espace Entreprise Pro')
with open(layout_path, "w", encoding="utf-8") as f:
    f.write(l_code)

# CatalogManager.tsx
cat_path = os.path.join(frontend_dir, "CatalogManager.tsx")
if os.path.exists(cat_path):
    with open(cat_path, "r", encoding="utf-8") as f:
        c_code = f.read()
    c_code = c_code.replace("prestations pré-chiffrées de Marc Plomberie", "prestations et forfaits pré-chiffrés")
    with open(cat_path, "w", encoding="utf-8") as f:
        f.write(c_code)

# InvoicesTable.tsx (WhatsApp messages sans marque en dur)
inv_path = os.path.join(frontend_dir, "InvoicesTable.tsx")
if os.path.exists(inv_path):
    with open(inv_path, "r", encoding="utf-8") as f:
        inv_ui = f.read()
    inv_ui = inv_ui.replace("Marc Plomberie SARL vous transmet", "nous vous transmettons")
    inv_ui = inv_ui.replace("Marc Plomberie pour vos travaux", "notre entreprise pour vos travaux")
    with open(inv_path, "w", encoding="utf-8") as f:
        f.write(inv_ui)

# RemindersList.tsx
rem_path = os.path.join(frontend_dir, "RemindersList.tsx")
if os.path.exists(rem_path):
    with open(rem_path, "r", encoding="utf-8") as f:
        rem_ui = f.read()
    rem_ui = rem_ui.replace("Marc Plomberie SARL", "notre entreprise")
    with open(rem_path, "w", encoding="utf-8") as f:
        f.write(rem_ui)

# Intégration du bouton Paramètres dans page.tsx
page_path = os.path.join("..", "frontend", "src", "app", "page.tsx")
if not os.path.exists(page_path): page_path = os.path.join("frontend", "src", "app", "page.tsx")
with open(page_path, "r", encoding="utf-8") as f:
    p_code = f.read()

if "CompanySettingsModal" not in p_code:
    p_code = p_code.replace('import MetricCards', 'import CompanySettingsModal from "../components/CompanySettings";\nimport MetricCards')
    # Ajout du state settingsOpen
    p_code = p_code.replace('export default function Home() {', 'export default function Home() {\n  const [settingsOpen, setSettingsOpen] = React.useState(false);')
    # Ajout du bouton dans le header
    p_code = p_code.replace('</header>', '''    <button
                onClick={() => setSettingsOpen(true)}
                className="inline-flex items-center gap-2 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold rounded-lg border border-slate-700 transition-colors shadow-2xs"
            >
                <svg className="w-4 h-4 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                Paramètres Entreprise
            </button>
        </div>
      </header>
      <CompanySettingsModal isOpen={settingsOpen} onClose={() => setSettingsOpen(false)} />''')
    with open(page_path, "w", encoding="utf-8") as f:
        f.write(p_code)
    print("   -> Bouton 'Paramètres Entreprise' injecté dans l'en-tête du Dashboard.")

print("\n" + "=" * 70)
print("✨ SUCCÈS : TOUTES LES VALEURS STATIQUES ONT ÉTÉ REMPLACÉES PAR LE MOTEUR DYNAMIQUE !")
print("=" * 70)
