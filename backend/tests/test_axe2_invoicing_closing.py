import json
import uuid
from sqlalchemy import text
from app.database import SessionLocal
from app.services.pdf_generator import PDFGenerator

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

def test_axe2_closing_pipeline():
    print("=" * 65)
    print("🏗️ TEST AXE 2 : FACTURE DE SOLDE (-30% ACOMPTE) + PV DE RÉCEPTION")
    print("=" * 65)

    db = SessionLocal()
    gen = PDFGenerator()

    try:
        # 1. Résolution Client et Entreprise
        client = db.execute(text("SELECT id, name, address, phone FROM clients WHERE tenant_id = :t LIMIT 1"), {"t": TENANT_ID}).mappings().first()
        company = db.execute(text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"), {"t": TENANT_ID}).mappings().first()
        client_id = client["id"]

        # 2. Création d'un devis signé avec acompte 30%
        print("\n[1/4] 📝 Préparation du Chantier & Devis Validé...")
        quote_id = str(uuid.uuid4())
        quote_num = "DEV-2026-CH-099"
        total_market_ht = 1190.0
        total_market_tva = 119.0
        total_market_ttc = 1309.0

        quote_items = [
            {"reference": "MO-QUALIF", "title": "Main d'œuvre qualifiée & Pose (3h)", "quantity": 3, "unit": "h", "unit_price_ht": 65.0, "vat_rate": 10.0, "total_ht": 195.0},
            {"reference": "CH-ATL-200", "title": "Chauffe-eau 200L Stéatite Atlantic", "quantity": 1, "unit": "u", "unit_price_ht": 850.0, "vat_rate": 10.0, "total_ht": 850.0},
            {"reference": "CH-GRP-SEC", "title": "Groupe de Sécurité & Siphon", "quantity": 1, "unit": "u", "unit_price_ht": 145.0, "vat_rate": 10.0, "total_ht": 145.0}
        ]

        db.execute(text("""
            INSERT INTO quotes (
                id, tenant_id, client_id, client_name, quote_number, number,
                total_ht, total_tva, total_ttc, amount_ht_cents, vat_rate, vat_amount_cents, amount_ttc_cents,
                status, items, issue_date
            ) VALUES (
                :id, :tid, :cid, :cname, :qnum, :qnum,
                :ht, :tva, :ttc, :ht_c, 10.0, :tva_c, :ttc_c,
                'signed', :items, CURRENT_DATE
            )
        """), {
            "id": quote_id, "tid": TENANT_ID, "cid": client_id, "cname": client["name"], "qnum": quote_num,
            "ht": total_market_ht, "tva": total_market_tva, "ttc": total_market_ttc,
            "ht_c": int(total_market_ht * 100), "tva_c": int(total_market_tva * 100), "ttc_c": int(total_market_ttc * 100),
            "items": json.dumps(quote_items)
        })

        # Création facture acompte 30%
        dep_id = str(uuid.uuid4())
        dep_ht = round(total_market_ht * 0.30, 2)
        dep_tva = round(total_market_tva * 0.30, 2)
        dep_ttc = round(total_market_ttc * 0.30, 2)
        dep_num = "FAC-AC30-099"

        db.execute(text("""
            INSERT INTO invoices (
                id, tenant_id, client_id, quote_id, invoice_number, number, client_name,
                total_ht, total_tva, total_ttc, amount_ht_cents, vat_amount_cents, amount_ttc_cents,
                status, is_paid, items, issue_date, due_date
            ) VALUES (
                :id, :tid, :cid, :qid, :num, :num, :cname,
                :ht, :tva, :ttc, :ht_c, :tva_c, :ttc_c,
                'paid', true, :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '10 days'
            )
        """), {
            "id": dep_id, "tid": TENANT_ID, "cid": client_id, "qid": quote_id, "num": dep_num, "cname": client["name"],
            "ht": dep_ht, "tva": dep_tva, "ttc": dep_ttc,
            "ht_c": int(dep_ht * 100), "tva_c": int(dep_tva * 100), "ttc_c": int(dep_ttc * 100),
            "items": json.dumps([{"reference": "ACOMPTE-30", "title": "Acompte 30%", "total_ht": dep_ht, "vat_rate": 10.0}])
        })
        print(f"  ✅ Devis signé : {quote_num} (Marché Total : {total_market_ttc:.2f} € TTC)")
        print(f"  ✅ Acompte 30% perçu : {dep_num} ({dep_ttc:.2f} € TTC)")

        # 3. Signature du PV de Réception de Chantier (Loi Spinetta)
        print("\n[2/4] 📋 Signature du PV de Réception de Chantier...")
        interv_id = str(uuid.uuid4())
        db.execute(text("""
            INSERT INTO interventions (
                id, tenant_id, client_id, client_name, address, title, status,
                quote_id, scheduled_date, scheduled_time, signer_name, signature_data, signed_at
            ) VALUES (
                :id, :tid, :cid, :cname, :addr, :title, 'completed',
                :qid, CURRENT_DATE, '16:00', :signer, 'data:image/png;base64,PV_SIGN_OK', NOW()
            )
        """), {
            "id": interv_id, "tid": TENANT_ID, "cid": client_id, "cname": client["name"],
            "addr": client["address"] or "12 rue de la Paix Paris",
            "title": "Remplacement Chauffe-eau et Groupe de Sécurité",
            "qid": quote_id, "signer": client["name"]
        })
        print(f"  ✅ PV de réception validé et signé sans réserve par {client['name']}")

        # 4. Génération de la Facture de Solde avec Déduction de l'Acompte
        print("\n[3/4] 💰 Génération de la Facture de Solde (Reste dû 70%)...")
        final_inv_id = str(uuid.uuid4())
        final_num = "FAC-2026-SOLDE-099"
        
        final_items = list(quote_items)
        final_items.append({
            "reference": "DED-ACOMPTE",
            "title": f"Déduction acompte 30% perçu ({dep_num})",
            "description": "Règlement encaissé",
            "quantity": 1,
            "unit": "forfait",
            "unit_price_ht": -dep_ht,
            "vat_rate": 10.0,
            "total_ht": -dep_ht
        })
        
        solde_ht = round(total_market_ht - dep_ht, 2)
        solde_tva = round(total_market_tva - dep_tva, 2)
        solde_ttc = round(solde_ht + solde_tva, 2)

        db.execute(text("""
            INSERT INTO invoices (
                id, tenant_id, client_id, quote_id, invoice_number, number, client_name,
                total_ht, total_tva, total_ttc, amount_ht_cents, vat_amount_cents, amount_ttc_cents, amount_due_cents,
                status, is_paid, is_overdue, items, issue_date, due_date
            ) VALUES (
                :id, :tid, :cid, :qid, :num, :num, :cname,
                :ht, :tva, :ttc, :ht_c, :tva_c, :ttc_c, :ttc_c,
                'issued', false, false, :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days'
            )
        """), {
            "id": final_inv_id, "tid": TENANT_ID, "cid": client_id, "qid": quote_id, "num": final_num, "cname": client["name"],
            "ht": solde_ht, "tva": solde_tva, "ttc": solde_ttc,
            "ht_c": int(solde_ht * 100), "tva_c": int(solde_tva * 100), "ttc_c": int(solde_ttc * 100),
            "items": json.dumps(final_items)
        })
        print(f"  ✅ Facture de Solde créée : {final_num}")
        print(f"     - Total Marché : {total_market_ttc:.2f} € TTC")
        print(f"     - Acompte Déduit : -{dep_ttc:.2f} € TTC")
        print(f"     - Net à Payer (70%) : {solde_ttc:.2f} € TTC")

        # 5. Génération et Validation des 3 Documents PDF de Clôture
        print("\n[4/4] 📄 Contrôle et Rendu PDF des 3 Documents Officiels...")
        
        # A. Facture de solde
        inv_data = {
            "invoice_number": final_num, "client_name": client["name"], "address": client["address"],
            "total_ht": solde_ht, "total_tva": solde_tva, "total_ttc": solde_ttc, "items": final_items, "is_invoice": True
        }
        pdf_solde = gen.generate_invoice_pdf(inv_data, dict(company) if company else {}, dict(client))
        assert len(pdf_solde) > 2000, "PDF Facture de solde invalide"
        print(f"  ✅ Facture de Solde PDF ({len(pdf_solde)} octets)")

        # B. PV de Réception
        interv_data = {
            "title": "Remplacement Chauffe-eau", "client_name": client["name"], "address": client["address"],
            "scheduled_date": "09/12/2026", "scheduled_time": "16:00", "signer_name": client["name"]
        }
        pdf_pv = gen.generate_intervention_pdf(interv_data, dict(company) if company else {}, dict(client))
        assert len(pdf_pv) > 1500, "PDF PV Réception invalide"
        print(f"  ✅ PV de Réception Décennale PDF ({len(pdf_pv)} octets)")

        # C. Attestation CERFA TVA 10%
        cerfa_data = {"invoice_number": final_num, "client_name": client["name"], "address": client["address"], "total_ttc": total_market_ttc}
        pdf_cerfa = gen.generate_cerfa_vat_pdf(cerfa_data, dict(company) if company else {}, dict(client))
        assert len(pdf_cerfa) > 1500, "PDF CERFA TVA invalide"
        print(f"  ✅ Attestation CERFA TVA 10% PDF ({len(pdf_cerfa)} octets)")

        # Nettoyage
        db.execute(text("DELETE FROM invoices WHERE id IN (:id1, :id2)"), {"id1": dep_id, "id2": final_inv_id})
        db.execute(text("DELETE FROM interventions WHERE id = :id"), {"id": interv_id})
        db.execute(text("DELETE FROM quotes WHERE id = :id"), {"id": quote_id})
        db.commit()
        print("\n🧹 Nettoyage des enregistrements de test effectué avec succès.")

        print("\n" + "=" * 65)
        print("🎯 VALIDATION AXE 2 : FACTURATION DE SOLDE & RÉCEPTION 100% OK")
        print("=" * 65)

    except Exception as e:
        db.rollback()
        print(f"\n❌ ERREUR LORS DU TEST AXE 2 : {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_axe2_closing_pipeline()
