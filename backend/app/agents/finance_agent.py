from sqlalchemy.orm import Session
from app.models import Invoice, Quote, Client
from datetime import datetime, timedelta
import uuid

def finance_agent(state: dict, db: Session):
    print("--- FINANCE AGENT: Gestion Client et Facturation ---")
    data = state["extracted_data"]
    t_id = state["tenant_id"]
    doc_type = state["doc_type"]
    
    # 1. Gestion du Client (CRM automatique)
    client_name = data.get("client_name", "Client Inconnu")
    client = db.query(Client).filter(Client.tenant_id == t_id, Client.name == client_name).first()
    
    if not client:
        client = Client(tenant_id=t_id, name=client_name)
        db.add(client)
        db.flush() # Pour récupérer l'ID du client immédiatement
    
    # 2. Création du document
    if doc_type == "facture":
        # Eviter les doublons de numéros
        base_num = data.get("invoice_number", f"FACT-{uuid.uuid4().hex[:6]}")
        existing = db.query(Invoice).filter(Invoice.tenant_id == t_id, Invoice.number == base_num).first()
        if existing:
            base_num += f"-{uuid.uuid4().hex[:4]}"

        new_doc = Invoice(
            tenant_id=t_id,
            number=base_num,
            client_name=client_name,
            client_id=client.id, # Liaison
            total_ht=data.get("total_ht", 0.0),
            total_tva=data.get("total_tva", 0.0),
            total_ttc=data.get("total_ttc", 0.0),
            due_date=datetime.utcnow() + timedelta(days=30)
        )
    else:
        new_doc = Quote(
            tenant_id=t_id,
            number=data.get("invoice_number", f"DEVIS-{uuid.uuid4().hex[:6]}"),
            client_name=client_name,
            client_id=client.id, # Liaison
            total_ht=data.get("total_ht", 0.0),
            total_tva=data.get("total_tva", 0.0),
            total_ttc=data.get("total_ttc", 0.0)
        )
    
    db.add(new_doc)
    db.commit()
    
    state["finance_status"] = "success"
    state["document_id"] = new_doc.id
    return state

def run_finance_agent(state: dict) -> dict:
    """
    Adaptateur entre LangGraph et finance_agent.

    Utilise la session SQLAlchemy deja presente
    dans l'etat du pipeline.
    """

    db = state.get("db")

    if db is None:
        raise ValueError(
            "Session SQLAlchemy absente de l'etat du pipeline."
        )

    result = finance_agent(state, db)

    if not isinstance(result, dict):
        raise TypeError(
            "finance_agent doit retourner un dictionnaire."
        )

    return result
