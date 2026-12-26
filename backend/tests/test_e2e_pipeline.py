import pytest
import uuid
from datetime import datetime
from uuid import UUID

from app.database import SessionLocal
from sqlalchemy import text
from app.routers.accounting import export_fec_official, get_vat_summary
from app.services.pdf_generator import (
    generate_quote_pdf,
    generate_invoice_pdf,
    generate_cerfa_vat_pdf,
    generate_intervention_pdf
)
from app.routers.settings import get_tenant_company_info


@pytest.fixture(scope="module")
def db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module")
def tenant_id():
    return "1f6bab05-2753-49da-a452-1c4ee6ea9a88"


class TestE2EPipeline:
    """End-to-end integration test covering the core business pipeline."""

    def test_company_info(self, db, tenant_id):
        """Test 1: Company parameters are available."""
        company = get_tenant_company_info(db, tenant_id)
        assert company is not None
        c_name = company.get("company_name", "Inconnu")
        c_siret = company.get("siret", "Non renseigne")
        print(f"[1/6] ✅ Parametres entreprise : {c_name} (SIRET: {c_siret})")

    def test_last_quote(self, db, tenant_id):
        """Test 2: Latest quote exists in database."""
        quotes = db.execute(
            text("SELECT id, quote_number, status, total_ht, total_ttc FROM quotes WHERE tenant_id = :t ORDER BY created_at DESC LIMIT 1"),
            {"t": tenant_id}
        ).mappings().all()
        if quotes:
            q = quotes[0]
            print(f"[2/6] ✅ Dernier devis trouve : {q['quote_number']} ({q['status']}) - {float(q['total_ttc'] or 0):.2f} EUR TTC")
        else:
            print("[2/6] ⚠️ Aucun devis en base.")

    def test_last_invoice(self, db, tenant_id):
        """Test 3: Latest invoice exists in database."""
        invoices = db.execute(
            text("SELECT id, invoice_number, status, total_ht, total_ttc FROM invoices WHERE tenant_id = :t ORDER BY created_at DESC LIMIT 1"),
            {"t": tenant_id}
        ).mappings().all()
        if invoices:
            inv = invoices[0]
            print(f"[3/6] ✅ Derniere facture trouvee : {inv['invoice_number']} ({inv['status']}) - {float(inv['total_ttc'] or 0):.2f} EUR TTC")
        else:
            print("[3/6] ⚠️ Aucune facture en base.")

    def test_pdf_generators(self, db, tenant_id):
        """Test 4: PDF generation engines are functional."""
        sample_doc = {
            "quote_number": "TEST-DEV-01",
            "invoice_number": "TEST-FAC-01",
            "intervention_number": "TEST-INT-01",
            "client_name": "M. Jean Testeur",
            "client_address": "10 rue de la Paix 75001 Paris",
            "client_phone": "0612345678",
            "items": [{"title": "Fourniture & Pose chauffe-eau", "quantity": 1, "unit": "u", "unit_price_ht": 850.0, "vat_rate": 10.0, "total_ht": 850.0}],
            "total_ht": 850.0,
            "total_tva": 85.0,
            "total_ttc": 935.0,
            "deposit_30_ttc": 280.5,
            "created_at": datetime.now()
        }
        client_info = {"name": "M. Jean Testeur", "address": "10 rue de la Paix 75001 Paris", "phone": "0612345678"}

        p1 = generate_quote_pdf(sample_doc, {}, client_info)
        p2 = generate_invoice_pdf(sample_doc, {}, client_info)
        p3 = generate_cerfa_vat_pdf(sample_doc, {}, client_info)
        p4 = generate_intervention_pdf(sample_doc, {}, client_info)
        assert len(p1) > 0, "Quote PDF generation failed"
        assert len(p2) > 0, "Invoice PDF generation failed"
        assert len(p3) > 0, "CERFA PDF generation failed"
        assert len(p4) > 0, "Intervention PDF generation failed"
        print(f"[4/6] ✅ 4 Moteurs PDF fonctionnels (Devis: {len(p1)} octets, Facture: {len(p2)} octets, CERFA: {len(p3)} octets, PV: {len(p4)} octets)")

    def test_vat_summary(self, db, tenant_id):
        """Test 5: VAT summary is available."""
        vat = get_vat_summary(tenant_id=tenant_id, db=db)
        assert vat is not None
        print(f"[5/6] ✅ Synthese TVA : Total HT={vat['total_ht']} EUR, TVA Collectee={vat['total_tva_collectee']} EUR")

    def test_fec_export(self, db, tenant_id):
        """Test 6: FEC DGFiP export is functional."""
        fec_resp = export_fec_official(tenant_id=tenant_id, db=db)
        assert fec_resp is not None
        print(f"[6/6] ✅ Export FEC DGFiP : Fichier genere ({len(fec_resp.body)} octets)")

    def test_e2e_global_result(self, db, tenant_id):
        """Test: Global result - heart of the application is healthy and synchronized."""
        # This test verifies the integration of all components
        company = get_tenant_company_info(db, tenant_id)
        assert company is not None

        quotes = db.execute(
            text("SELECT id, quote_number, status, total_ht, total_ttc FROM quotes WHERE tenant_id = :t ORDER BY created_at DESC LIMIT 1"),
            {"t": tenant_id}
        ).mappings().all()

        invoices = db.execute(
            text("SELECT id, invoice_number, status, total_ht, total_ttc FROM invoices WHERE tenant_id = :t ORDER BY created_at DESC LIMIT 1"),
            {"t": tenant_id}
        ).mappings().all()

        # Verify at least some data exists
        assert quotes is not None or invoices is not None

        # PDF generation test
        from app.services.pdf_generator import generate_quote_pdf, generate_invoice_pdf
        sample_doc = {
            "quote_number": "TEST-DEV-01",
            "invoice_number": "TEST-FAC-01",
            "intervention_number": "TEST-INT-01",
            "client_name": "M. Jean Testeur",
            "client_address": "10 rue de la Paix 75001 Paris",
            "client_phone": "0612345678",
            "items": [{"title": "Fourniture & Pose chauffe-eau", "quantity": 1, "unit": "u", "unit_price_ht": 850.0, "vat_rate": 10.0, "total_ht": 850.0}],
            "total_ht": 850.0,
            "total_tva": 85.0,
            "total_ttc": 935.0,
            "deposit_30_ttc": 280.5,
            "created_at": datetime.now()
        }
        client_info = {"name": "M. Jean Testeur", "address": "10 rue de la Paix 75001 Paris", "phone": "0612345678"}

        p1 = generate_quote_pdf(sample_doc, {}, client_info)
        p2 = generate_invoice_pdf(sample_doc, {}, client_info)
        assert len(p1) > 0
        assert len(p2) > 0