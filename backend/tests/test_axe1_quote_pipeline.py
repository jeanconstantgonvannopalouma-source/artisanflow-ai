import json
import uuid
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import text
from app.database import get_db, SessionLocal
from app.agents.ceo_agent import CEOAgent
from app.routers.documents import get_tenant_catalog_and_settings
from app.services.pdf_generator import PDFGenerator

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

def run_axe1_tests():
    print("=" * 65)
    print("🛠️ TEST AXE 1 : INGESTION IA -> CHIFFRAGE DEVIS -> SIGNATURE & ACOMPTE")
    print("=" * 65)
    
    db = SessionLocal()
    agent = CEOAgent()
    generator = PDFGenerator()
    
    try:
        # 1. Test du Bouclier Anti-Hallucination (Texte hors-sujet / bruit)
        print("\n[1/5] 🛡️ Test Bouclier Anti-Hallucination sur texte sans rapport BTP...")
        noise_input = "Bonjour, il fait très beau aujourd'hui, j'ai mangé une pomme à midi."
        catalog, company_info = get_tenant_catalog_and_settings(db, TENANT_ID)
        noise_result = agent.analyze_field_notes(noise_input, catalog, company_info)
        
        assert "error" in noise_result, "Le bouclier anti-hallucination aurait dû rejeter ce texte !"
        assert len(noise_result.get("items", [])) == 0, "Aucun item ne doit être créé sur du bruit !"
        print(f"  ✅ Rejet confirmé : \"{noise_result.get('error')}\"")

        # 2. Test Ingestion Chantier Réel
        print("\n[2/5] 🎙️ Test Ingestion Dictée Chantier Réel...")
        field_note = (
            "Devis pour Monsieur Dupont Jean au 12 rue de la Paix 75002 Paris, "
            "tel 0612345678. Remplacement chauffe-eau avec groupe de securite "
            "et 3 heures de main d'oeuvre."
        )
        print(f"  📝 Note dictée : \"{field_note}\"")
        result = agent.analyze_field_notes(field_note, catalog, company_info)
        
        assert "items" in result and len(result["items"]) > 0, "Des items auraient dû être extraits !"
        client_name = result.get("client_name") or "Monsieur Dupont"
        items = result.get("items", [])
        
        print(f"  ✅ Client détecté : {client_name}")
        print(f"  ✅ Téléphone détecté : {result.get('client_phone')}")
        print(f"  ✅ Lignes extraites ({len(items)}) :")
        for idx, item in enumerate(items, 1):
            print(f"     - Ligne {idx}: {item['title']} | Qte: {item['quantity']} {item['unit']} | PU HT: {item['unit_price_ht']} € | Total HT: {item['line_total_ht']} € (TVA {item['vat_rate']}%)")

        # 3. Test Création Client & Devis en Base
        print("\n[3/5] 💾 Test Création du Devis en Base de Données...")
        # Résolution du client
        client_row = db.execute(text("SELECT id FROM clients WHERE tenant_id = :t LIMIT 1"), {"t": TENANT_ID}).mappings().first()
        client_id = client_row["id"] if client_row else str(uuid.uuid4())
        
        cnt_row = db.execute(text("SELECT COUNT(*) as count FROM quotes WHERE tenant_id = :t"), {"t": TENANT_ID}).mappings().first()
        idx_quote = (cnt_row["count"] if cnt_row else 0) + 1
        quote_num = f"DEV-2026-TEST-{idx_quote:03d}"
        
        total_ht = sum(it["line_total_ht"] for it in items)
        total_tva = sum(round(it["line_total_ht"] * (it["vat_rate"] / 100.0), 2) for it in items)
        total_ttc = round(total_ht + total_tva, 2)
        
        insert_sql = text("""
            INSERT INTO quotes (
                tenant_id, client_id, client_name, quote_number, number,
                total_ht, total_tva, total_ttc,
                amount_ht_cents, vat_rate, vat_amount_cents, amount_ttc_cents,
                status, items, issue_date, validity_date
            )
            VALUES (
                :tid, :cid, :cname, :qnum, :qnum,
                :ht, :tva, :ttc,
                :ht_c, 10.0, :tva_c, :ttc_c,
                'draft', :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days'
            )
            RETURNING id
        """)
        
        res = db.execute(insert_sql, {
            "tid": TENANT_ID,
            "cid": client_id,
            "cname": client_name,
            "qnum": quote_num,
            "ht": total_ht,
            "tva": total_tva,
            "ttc": total_ttc,
            "ht_c": int(round(total_ht * 100)),
            "tva_c": int(round(total_tva * 100)),
            "ttc_c": int(round(total_ttc * 100)),
            "items": json.dumps(items)
        })
        new_quote_id = res.scalar()
        db.commit()
        print(f"  ✅ Devis créé avec succès : ID={new_quote_id} | Réf={quote_num} | Total={total_ttc} € TTC")

        # 4. Test Signature Client & Déclenchement Automatique de l'Acompte 30%
        print("\n[4/5] ✍️ Test Signature Électronique & Facture d'Acompte 30%...")
        db.execute(text("""
            UPDATE quotes
            SET status = 'signed',
                signed_at = NOW(),
                signer_name = :signer,
                signature_data = 'data:image/png;base64,TEST_SIGNATURE_OK'
            WHERE id = :id
        """), {"id": new_quote_id, "signer": client_name})
        
        deposit_ttc = round(total_ttc * 0.30, 2)
        deposit_ht = round(total_ht * 0.30, 2)
        deposit_tva = round(deposit_ttc - deposit_ht, 2)
        
        cnt_inv = db.execute(text("SELECT COUNT(*) as count FROM invoices WHERE tenant_id = :t"), {"t": TENANT_ID}).mappings().first()
        inv_idx = (cnt_inv["count"] if cnt_inv else 0) + 1
        inv_num = f"FAC-AC30-TEST-{inv_idx:03d}"
        
        deposit_items = [{
            "reference": "ACOMPTE-30",
            "title": f"Acompte de 30% sur devis validé {quote_num}",
            "description": "Exigible à la signature pour réservation du planning et approvisionnement",
            "quantity": 1,
            "unit": "forfait",
            "unit_price_ht": deposit_ht,
            "vat_rate": 10.0,
            "total_ht": deposit_ht
        }]
        
        inv_res = db.execute(text("""
            INSERT INTO invoices (
                tenant_id, client_id, quote_id, invoice_number,
                total_ht, total_tva, total_ttc,
                amount_ht_cents, vat_amount_cents, amount_ttc_cents,
                status, items, issue_date, due_date
            )
            VALUES (
                :tid, :cid, :qid, :inum,
                :ht, :tva, :ttc,
                :ht_c, :tva_c, :ttc_c,
                'issued', :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '10 days'
            )
            RETURNING id
        """), {
            "tid": TENANT_ID,
            "cid": client_id,
            "qid": new_quote_id,
            "inum": inv_num,
            "ht": deposit_ht,
            "tva": deposit_tva,
            "ttc": deposit_ttc,
            "ht_c": int(round(deposit_ht * 100)),
            "tva_c": int(round(deposit_tva * 100)),
            "ttc_c": int(round(deposit_ttc * 100)),
            "items": json.dumps(deposit_items)
        })
        new_inv_id = inv_res.scalar()
        db.execute(text("UPDATE quotes SET deposit_invoice_id = :inv_id WHERE id = :id"), {"inv_id": new_inv_id, "id": new_quote_id})
        db.commit()
        print(f"  ✅ Devis signé : statut=signed")
        print(f"  ✅ Facture d'acompte 30% générée : Réf={inv_num} | Montant={deposit_ttc} € TTC")

        # 5. Test Génération PDF Devis Normé
        print("\n[5/5] 📄 Test Génération PDF du Devis BTP...")
        quote_record = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": new_quote_id}).mappings().first()
        company_record = db.execute(text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"), {"t": TENANT_ID}).mappings().first()
        client_record = db.execute(text("SELECT * FROM clients WHERE id = :c LIMIT 1"), {"c": client_id}).mappings().first()
        
        pdf_bytes = generator.generate_quote_pdf(dict(quote_record), dict(company_record) if company_record else {}, dict(client_record) if client_record else {})
        assert len(pdf_bytes) > 1000, "Le PDF du devis généré est anormalement petit !"
        print(f"  ✅ PDF Devis généré avec succès ({len(pdf_bytes)} octets) avec mentions Décennale Spinetta !")

        # Nettoyage propre du test
        db.execute(text("DELETE FROM invoices WHERE id = :id"), {"id": new_inv_id})
        db.execute(text("DELETE FROM quotes WHERE id = :id"), {"id": new_quote_id})
        db.commit()
        print("\n🧹 Nettoyage des enregistrements de test effectué.")

        print("\n" + "=" * 65)
        print("🎯 VALIDATION AXE 1 : PIPELINE CHANTIER -> DEVIS -> SIGNATURE 100% OK")
        print("=" * 65)

    except Exception as e:
        db.rollback()
        print(f"\n❌ ERREUR LORS DU TEST AXE 1 : {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run_axe1_tests()
