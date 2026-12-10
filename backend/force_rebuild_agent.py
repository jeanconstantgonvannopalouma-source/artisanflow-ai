# backend/force_rebuild_agent.py
import os
import shutil
from pathlib import Path

def rebuild():
    base_dir = Path("app/agents")
    agent_file = base_dir / "ceo_agent.py"
    init_file = base_dir / "__init__.py"

    print(f"--- NETTOYAGE DES AGENTS ---")
    
    # 1. Supprimer le dossier s'il existe par erreur au lieu du fichier
    folder_err = base_dir / "ceo_agent"
    if folder_err.is_dir():
        print(f"Suppression du dossier erroné {folder_err}")
        shutil.rmtree(folder_err)

    # 2. S'assurer que le dossier app/agents existe
    base_dir.mkdir(parents=True, exist_ok=True)

    # 3. Créer le fichier __init__.py pour que Python reconnaisse le dossier
    init_file.write_text("", encoding="utf-8")

    # 4. Écrire le code de CEOAgent
    agent_code = """import re
from datetime import datetime, timedelta
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from app.models import Client, Invoice, Reminder

class CEOAgent:
    def __init__(self, db: Session, tenant_id: UUID):
        self.db = db
        self.tenant_id = tenant_id

    def process_raw_text(self, text: str):
        print(f"[CEO Agent] Analyse du texte: {text[:50]}...")
        
        # Extraction simplifiée
        client_name = "Client Inconnu"
        client_match = re.search(r"Client\s*:\s*([^,\\n]+)", text, re.I)
        if client_match:
            client_name = client_match.group(1).strip()
        
        # Recherche montants HT
        amounts = re.findall(r"(\d+(?:[.,]\d+)?)\s*€?\s*HT", text, re.I)
        total_ht = sum(float(a.replace(",", ".")) for a in amounts) if amounts else 150.0
        
        total_tva = total_ht * 0.10
        total_ttc = total_ht + total_tva

        # Gestion Client
        client = self.db.query(Client).filter(Client.tenant_id == self.tenant_id).filter(
            (Client.name.ilike(f"%{client_name}%")) | (Client.company_name.ilike(f"%{client_name}%"))
        ).first()

        if not client:
            client = Client(
                id=uuid4(),
                tenant_id=self.tenant_id,
                name=client_name,
                client_name=client_name,
                email="contact@example.com"
            )
            self.db.add(client)
            self.db.flush()

        # Création Facture
        inv_num = f"FACT-{datetime.now().strftime('%y%m')}-{uuid4().hex[:4].upper()}"
        invoice = Invoice(
            id=uuid4(),
            tenant_id=self.tenant_id,
            client_id=client.id,
            client_name=client.name,
            number=inv_num,
            invoice_number=inv_num,
            total_ht=total_ht,
            total_tva=total_tva,
            total_ttc=total_ttc,
            amount_ht_cents=int(total_ht * 100),
            amount_ttc_cents=int(total_ttc * 100),
            due_date=(datetime.now() + timedelta(days=30)).date(),
            status="sent",
            is_paid=False
        )
        self.db.add(invoice)
        self.db.commit()
        
        return {"status": "created", "invoice": inv_num, "total": total_ttc}

    def process_uploaded_file(self, filename, content):
        return self.process_raw_text(f"Fichier {filename}")

    def process_voice_note(self, content):
        return self.process_raw_text("Note vocale")
"""
    agent_file.write_text(agent_code, encoding="utf-8")
    print(f"[OK] Fichier créé : {agent_file}")

    # 5. TEST D'IMPORTATION IMMEDIAT
    print(f"\n--- TEST D'IMPORTATION ---")
    try:
        from app.agents.ceo_agent import CEOAgent
        print("[SUCCÈS] La classe CEOAgent est maintenant reconnue par Python !")
    except ImportError as e:
        print(f"[ERREUR] Toujours impossible d'importer : {e}")

if __name__ == "__main__":
    rebuild()