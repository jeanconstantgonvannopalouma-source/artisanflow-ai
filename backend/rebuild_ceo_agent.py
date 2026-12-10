# backend/rebuild_ceo_agent.py
from pathlib import Path

agent_path = Path("app/agents/ceo_agent.py")
agent_path.parent.mkdir(parents=True, exist_ok=True)

agent_code = '''import re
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
        
        # 1. Extraction basique par Regex (Simulation IA)
        # En production, on utiliserait un LLM (OpenAI/Mistral) ici.
        client_match = re.search(r"Client\s*:\s*([^,\\n]+)", text, re.I)
        client_name = client_match.group(1).strip() if client_match else "Client Inconnu"
        
        amounts = re.findall(r"(\d+(?:[.,]\d+)?)\s*€?\s*HT", text, re.I)
        total_ht = sum(float(a.replace(",", ".")) for a in amounts) if amounts else 150.0
        
        tva_rate = 0.10 # Par defaut 10% (Batiment)
        if "20%" in text: tva_rate = 0.20
        elif "5.5%" in text: tva_rate = 0.055
        
        total_tva = total_ht * tva_rate
        total_ttc = total_ht + total_tva

        # 2. Gestion du Client (Recherche ou Creation)
        client = self.db.query(Client).filter(
            Client.tenant_id == self.tenant_id,
            Client.name.ilike(f"%{client_name}%")
        ).first()

        if not client:
            client = Client(
                id=uuid4(),
                tenant_id=self.tenant_id,
                name=client_name,
                client_name=client_name,
                email=f"{client_name.lower().replace(' ', '.')}@example.com",
                address="Adresse extraite automatiquement"
            )
            self.db.add(client)
            self.db.flush()

        # 3. Creation de la Facture
        invoice_number = f"FACT-{datetime.now().strftime('%Y%m')}-{uuid4().hex[:4].upper()}"
        new_invoice = Invoice(
            id=uuid4(),
            tenant_id=self.tenant_id,
            client_id=client.id,
            client_name=client.name,
            number=invoice_number,
            invoice_number=invoice_number,
            total_ht=total_ht,
            total_tva=total_tva,
            total_ttc=total_ttc,
            amount_ht_cents=int(total_ht * 100),
            amount_ttc_cents=int(total_ttc * 100),
            due_date=(datetime.now() + timedelta(days=30)).date(),
            status="sent",
            is_paid=False
        )
        self.db.add(new_invoice)

        # 4. Preparation d'une relance automatique (R1)
        new_reminder = Reminder(
            id=uuid4(),
            tenant_id=self.tenant_id,
            invoice_id=new_invoice.id,
            status="draft",
            content=f"Bonjour {client.name}, votre facture {invoice_number} arrive bientot a echeance.",
            message=f"Bonjour {client.name}, votre facture {invoice_number} arrive bientot a echeance."
        )
        self.db.add(new_reminder)
        
        self.db.commit()
        
        return {
            "client": client.name,
            "invoice_number": invoice_number,
            "total_ttc": total_ttc,
            "status": "created"
        }

    def process_uploaded_file(self, filename, content):
        # Simulation d'extraction OCR
        return self.process_raw_text(f"Fichier {filename} analyse. Montant estimé 500€ HT.")

    def process_voice_note(self, audio_content):
        # Simulation de transcription Whisper
        return self.process_raw_text("Note vocale transcrite: Facture 200€ HT pour client test.")
'''

agent_path.write_text(agent_code, encoding="utf-8")
print(f"[OK] Agent CEO cree dans {agent_path}")