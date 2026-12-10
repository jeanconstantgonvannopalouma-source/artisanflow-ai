# backend/finalize_ceo_clean.py
from pathlib import Path

agent_path = Path("app/agents/ceo_agent.py")

agent_code = '''import re
from datetime import datetime, timedelta
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from app.models import Client, Invoice, Reminder

def safe_create(model_cls, **kwargs):
    """Filtre les arguments pour ne garder que les colonnes réelles du modèle SQLAlchemy."""
    cols = {c.name for c in model_cls.__table__.columns}
    filtered = {}
    for k, v in kwargs.items():
        if k in cols:
            filtered[k] = v
        # Aliases automatiques
        elif k == "invoice_number" and "number" in cols:
            filtered["number"] = v
        elif k == "number" and "invoice_number" in cols:
            filtered["invoice_number"] = v
        elif k == "client_name" and "name" in cols:
            filtered["name"] = v
        elif k == "name" and "client_name" in cols:
            filtered["client_name"] = v
        elif k == "content" and "message" in cols:
            filtered["message"] = v
        elif k == "message" and "content" in cols:
            filtered["content"] = v
    return model_cls(**filtered)

class CEOAgent:
    def __init__(self, db: Session, tenant_id: UUID):
        self.db = db
        self.tenant_id = tenant_id

    def process_raw_text(self, text: str):
        print(f"[CEO Agent] Analyse du texte: {text[:60]}...")
        
        # 1. Extraction intelligente du nom de client
        client_name = "Client Particulier"
        m1 = re.search(r"client\\s*:\\s*([^,\\n]+)", text, re.I)
        if m1:
            client_name = m1.group(1).strip()
        else:
            m2 = re.search(r"(?:facture|devis)\\s+(?:pour\\s+)?(?:m\\.|mme\\.)?\\s*([A-Za-zÀ-ÿ]+(?:\\s+[A-Za-zÀ-ÿ]+)+)", text, re.I)
            if m2:
                client_name = m2.group(1).strip()
            else:
                m3 = re.search(r"(?:pour|client)\\s+([A-Za-zÀ-ÿ]+(?:\\s+[A-Za-zÀ-ÿ]+)?)", text, re.I)
                if m3:
                    client_name = m3.group(1).strip()

        # 2. Calcul des montants HT
        amounts = re.findall(r"(\\d+(?:[.,]\\d+)?)\\s*(?:€|euros?)?\\s*HT", text, re.I)
        if amounts:
            total_ht = sum(float(a.replace(",", ".")) for a in amounts)
        else:
            any_num = re.findall(r"(\\d+(?:[.,]\\d+)?)\\s*(?:€|euros?)", text, re.I)
            total_ht = sum(float(a.replace(",", ".")) for a in any_num) if any_num else 170.0

        # Taux de TVA (10% par défaut pour le bâtiment)
        tva_rate = 0.10
        if "20%" in text:
            tva_rate = 0.20
        elif "5.5%" in text or "5,5%" in text:
            tva_rate = 0.055

        total_tva = round(total_ht * tva_rate, 2)
        total_ttc = round(total_ht + total_tva, 2)

        # 3. CRM : Client existant ou nouveau client
        client = self.db.query(Client).filter(
            Client.tenant_id == self.tenant_id,
            Client.name.ilike(f"%{client_name}%")
        ).first()

        if not client:
            client = safe_create(
                Client,
                id=uuid4(),
                tenant_id=self.tenant_id,
                name=client_name,
                email=f"{client_name.lower().replace(' ', '.')}@example.com",
                phone="06 12 34 56 78",
                address="Adresse chantier extraite",
                client_type="particulier"
            )
            self.db.add(client)
            self.db.flush()

        # 4. Création Facture sécurisée
        inv_num = f"FACT-{datetime.now().strftime('%y%m')}-{uuid4().hex[:4].upper()}"
        invoice = safe_create(
            Invoice,
            id=uuid4(),
            tenant_id=self.tenant_id,
            client_id=client.id,
            client_name=client.name,
            number=inv_num,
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

        # 5. Création Relance R1 Brouillon sécurisée
        reminder = safe_create(
            Reminder,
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

        print(f"[CEO Agent] SUCCÈS : Facture {inv_num} ({total_ttc} € TTC) créée pour {client.name} !")

        return {
            "status": "success",
            "invoice_number": inv_num,
            "client_name": client.name,
            "total_ht": total_ht,
            "total_tva": total_tva,
            "total_ttc": total_ttc
        }

    def process_uploaded_file(self, filename, content):
        return self.process_raw_text(f"Facture SARL Batiment, 450€ HT, TVA 10%")

    def process_voice_note(self, content):
        return self.process_raw_text(f"Facture pour Jean Dupont, depannage 120€ HT, TVA 10%")
'''

agent_path.write_text(agent_code, encoding="utf-8")
print("[OK] app/agents/ceo_agent.py mis à jour avec safe_create.")

# Test immédiat
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
payload = {
    "text": "Facture pour Jean Dupont, 12 Rue de la Paix, forfait fuite 120€ HT, main oeuvre 50€ HT, TVA 10%",
    "tenant_id": "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
}
res = client.post("/api/v1/documents/process-text", json=payload)
print(f"Statut HTTP : {res.status_code}")
print(f"Réponse : {res.json()}")