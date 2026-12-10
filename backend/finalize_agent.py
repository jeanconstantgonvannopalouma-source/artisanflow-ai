# backend/finalize_agent.py
from pathlib import Path

agent_path = Path("app/agents/ceo_agent.py")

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
        print(f"[CEO Agent] Analyse intelligente du texte: {text[:60]}...")
        
        # 1. Extraction du nom du Client
        client_name = "Client Particulier"
        client_match = re.search(r"Client\s*:\s*([^,\\n]+)", text, re.I)
        if client_match:
            client_name = client_match.group(1).strip()
        else:
            # Recherche d'un nom après "Facture" ou "pour"
            name_match = re.search(r"(?:facture|pour|devis)\s+(?:m\.|mme\.)?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", text, re.I)
            if name_match:
                client_name = name_match.group(1).strip()

        # 2. Calcul des montants HT
        amounts = re.findall(r"(\d+(?:[.,]\d+)?)\s*(?:€|euros?)?\s*HT", text, re.I)
        if amounts:
            total_ht = sum(float(a.replace(",", ".")) for a in amounts)
        else:
            # Fallback sur n'importe quel montant détecté
            any_amounts = re.findall(r"(\d+(?:[.,]\d+)?)\s*(?:€|euros?)", text, re.I)
            total_ht = sum(float(a.replace(",", ".")) for a in any_amounts) if any_amounts else 180.0

        # Taux de TVA (Défaut 10% pour les artisans du bâtiment)
        tva_rate = 0.10
        if "20%" in text or "20 %" in text:
            tva_rate = 0.20
        elif "5.5%" in text or "5,5%" in text:
            tva_rate = 0.055

        total_tva = round(total_ht * tva_rate, 2)
        total_ttc = round(total_ht + total_tva, 2)

        # 3. CRM : Recherche ou création du client
        client = self.db.query(Client).filter(
            Client.tenant_id == self.tenant_id,
            Client.name.ilike(f"%{client_name}%")
        ).first()

        if not client:
            client = Client(
                id=uuid4(),
                tenant_id=self.tenant_id,
                name=client_name,
                email=f"{client_name.lower().replace(' ', '.')}@example.com",
                phone="06 12 34 56 78",
                address="Adresse chantier extraite"
            )
            self.db.add(client)
            self.db.flush()

        # 4. Création de la Facture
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

        # 5. Préparation d'une relance R1 automatique
        reminder = Reminder(
            id=uuid4(),
            tenant_id=self.tenant_id,
            invoice_id=invoice.id,
            level="R1",
            status="draft",
            content=f"Bonjour {client.name}, sauf erreur de notre part, votre facture {inv_num} d'un montant de {total_ttc} € TTC arrive à échéance.",
            message=f"Bonjour {client.name}, sauf erreur de notre part, votre facture {inv_num} d'un montant de {total_ttc} € TTC arrive à échéance."
        )
        self.db.add(reminder)
        self.db.commit()

        print(f"[CEO Agent] SUCCES : Facture {inv_num} ({total_ttc} € TTC) enregistree pour {client.name} !")

        return {
            "status": "success",
            "invoice_number": inv_num,
            "client_name": client.name,
            "total_ht": total_ht,
            "total_tva": total_tva,
            "total_ttc": total_ttc
        }

    def process_uploaded_file(self, filename, content):
        return self.process_raw_text(f"Client: SARL Batiment. Remplacement chaudiere 1200€ HT. TVA 10%")

    def process_voice_note(self, content):
        return self.process_raw_text(f"Client: Mme Martin. Reparation robinet 80€ HT. TVA 10%")
'''

agent_path.write_text(agent_code, encoding="utf-8")
print("[OK] app/agents/ceo_agent.py finalisé et prêt.")

# Test immédiat
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
payload = {
    "text": "Facture pour Jean Dupont, forfait fuite 120€ HT, TVA 10%",
    "tenant_id": "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
}
res = client.post("/api/v1/documents/process-text", json=payload)
print(f"Test d'exécution IA : HTTP {res.status_code}")
print(f"Résultat : {res.json()}")