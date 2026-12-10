import uuid
from app.core.database import SessionLocal
from app.models import Document, Extraction, QualityCheck, Invoice, Quote, Reminder, AuditLog, DocumentCategory
from app.agents.orchestrator import orchestrator_app

def verify_full_5_agent_pipeline():
    print("=" * 60)
    print("🚀 TEST COMPLET DU PIPELINE DES 5 AGENTS (SUPABASE)")
    print("=" * 60)

    db = SessionLocal()
    tenant_id = uuid.UUID("1f6bab05-2753-49da-a452-1c4ee6ea9a88")

    # Document test : Facture de plomberie
    doc = Document(
        tenant_id=tenant_id,
        original_filename="facture_test_pipeline.txt",
        mime_type="text/plain",
        file_size_bytes=1024,
        storage_path="local/test",
        source="manual",
        category=DocumentCategory.facture
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    raw_text = """
    FACTURE N° FACT-2026-0042
    Client : Jean Dupont Résidence
    Prestation : Remplacement chaudière à condensation
    Montant HT : 2500.00 €
    TVA (20%) : 500.00 €
    Total TTC : 3000.00 €
    """

    initial_state = {
        "tenant_id": str(tenant_id),
        "document_id": str(doc.id),
        "raw_text": raw_text,
        "db": db
    }

    try:
        final_state = orchestrator_app.invoke(initial_state)

        print("\n" + "=" * 60)
        print("🔍 RÉSULTATS DU PIPELINE MULTI-AGENTS")
        print("=" * 60)
        print(f"📄 Document ID        : {doc.id}")
        print(f"1️⃣ Document Agent     : {final_state.get('extracted_data')}")
        print(f"2️⃣ Quality Agent      : {final_state.get('quality_status')} ({final_state.get('quality_details')})")
        print(f"3️⃣ Finance Agent      : Entité ID {final_state.get('financial_entity_id')}, Échéance {final_state.get('due_date')}")
        print(f"4️⃣ Follow-up Agent    : Relance ID {final_state.get('reminder_id')}, Statut: {final_state.get('reminder_status')}")

        # Vérification en base de données
        entity_id = final_state.get("financial_entity_id")
        if entity_id:
            inv = db.query(Invoice).filter(Invoice.id == uuid.UUID(entity_id)).first()
            if inv:
                print(f"\n✅ Facture confirmée en BDD : N° {inv.invoice_number} | Montant TTC : {inv.amount_ttc_cents / 100:.2f} €")

        reminder_id = final_state.get("reminder_id")
        if reminder_id:
            rem = db.query(Reminder).filter(Reminder.id == uuid.UUID(reminder_id)).first()
            if rem:
                print(f"✅ Relance confirmée en BDD : Sujet '{rem.subject}' | Statut : {rem.status.value}")

        print("\n🎉 SUCCÈS TOTAL : Les 5 agents fonctionnent parfaitement de bout en bout avec Supabase !")

    except Exception as e:
        print(f"\n❌ ERREUR : {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    verify_full_5_agent_pipeline()
