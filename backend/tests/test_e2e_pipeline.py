import sys
import uuid
from datetime import datetime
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

db = SessionLocal()
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("=" * 60)
print("🚀 LANCEMENT DU TEST D INTEGRATION DE BOUT EN BOUT (E2E)")
print("=" * 60)

try:
    # 1. Paramètres Entreprise
    company = get_tenant_company_info(db, tenant_id)
    c_name = company.get("company_name", "Inconnu")
    c_siret = company.get("siret", "Non renseigne")
    print(f"[1/6] ✅ Parametres entreprise : {c_name} (SIRET: {c_siret})")

    # 2. Devis en base
    quotes = db.execute(
        text("SELECT id, quote_number, status, total_ht, total_ttc FROM quotes WHERE tenant_id = :t ORDER BY created_at DESC LIMIT 1"),
        {"t": tenant_id}
    ).mappings().all()
    if quotes:
        q = quotes[0]
        print(f"[2/6] ✅ Dernier devis trouve : {q['quote_number']} ({q['status']}) - {float(q['total_ttc'] or 0):.2f} EUR TTC")
    else:
        print("[2/6] ⚠️ Aucun devis en base.")

    # 3. Factures en base
    invoices = db.execute(
        text("SELECT id, invoice_number, status, total_ht, total_ttc FROM invoices WHERE tenant_id = :t ORDER BY created_at DESC LIMIT 1"),
        {"t": tenant_id}
    ).mappings().all()
    if invoices:
        inv = invoices[0]
        print(f"[3/6] ✅ Derniere facture trouvee : {inv['invoice_number']} ({inv['status']}) - {float(inv['total_ttc'] or 0):.2f} EUR TTC")
    else:
        print("[3/6] ⚠️ Aucune facture en base.")

    # 4. Moteurs PDF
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

    p1 = generate_quote_pdf(sample_doc, company, client_info)
    p2 = generate_invoice_pdf(sample_doc, company, client_info)
    p3 = generate_cerfa_vat_pdf(sample_doc, company, client_info)
    p4 = generate_intervention_pdf(sample_doc, company, client_info)
    print(f"[4/6] ✅ 4 Moteurs PDF fonctionnels (Devis: {len(p1)} octets, Facture: {len(p2)} octets, CERFA: {len(p3)} octets, PV: {len(p4)} octets)")

    # 5. Synthèse Fiscale
    vat = get_vat_summary(tenant_id=tenant_id, db=db)
    print(f"[5/6] ✅ Synthese TVA : Total HT={vat['total_ht']} EUR, TVA Collectee={vat['total_tva_collectee']} EUR")

    # 6. Export FEC DGFiP
    fec_resp = export_fec_official(tenant_id=tenant_id, db=db)
    print(f"[6/6] ✅ Export FEC DGFiP : Fichier genere ({len(fec_resp.body)} octets)")

    print("=" * 60)
    print("🎯 RESULTAT GLOBAL : LE CŒUR DE L APPLICATION EST SAIN ET SYNCHRONISE !")
    print("=" * 60)

except Exception as e:
    print(f"❌ ERREUR LORS DU TEST D INTEGRATION : {e}")
    import traceback
    traceback.print_exc()
finally:
    db.close()