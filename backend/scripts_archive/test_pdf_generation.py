from app.database import engine
from sqlalchemy import text
from app.services.pdf_generator import generate_cerfa_vat_pdf, generate_invoice_pdf
from app.routers.settings import get_tenant_company_info

with engine.connect() as conn:
    # 1. Recuperer une facture existante
    inv = conn.execute(text("SELECT * FROM invoices LIMIT 1")).mappings().first()
    if not inv:
        print("Aucune facture trouvee pour le test.")
    else:
        inv_dict = dict(inv)
        tenant_id = str(inv["tenant_id"])
        
        # Settings
        settings = get_tenant_company_info(conn, tenant_id)
        
        # Client
        client = None
        if inv["client_id"]:
            cl = conn.execute(text("SELECT * FROM clients WHERE id = :cid"), {"cid": inv["client_id"]}).mappings().first()
            if cl:
                client = dict(cl)
                
        print(f"Test generation PDF pour la facture {inv_dict.get('invoice_number', 'FAC-TEST')}...")
        
        # Test Cerfa PDF
        cerfa_bytes = generate_cerfa_vat_pdf(inv_dict, settings, client)
        print(f" - Cerfa 13948*05 genere avec succes ({len(cerfa_bytes)} octets) !")
        
        # Test Invoice PDF
        inv_bytes = generate_invoice_pdf(inv_dict, settings, client)
        print(f" - Facture legale PDF generee avec succes ({len(inv_bytes)} octets) !")

