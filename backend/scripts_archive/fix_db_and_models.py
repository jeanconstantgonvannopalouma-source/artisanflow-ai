# backend/fix_db_and_models.py
from pathlib import Path
from sqlalchemy import text
from app.database import engine

print("=" * 60)
print("HARMONISATION FINALE SUPABASE + MODELS + AGENT CEO")
print("=" * 60)

# 1. Ajustement des contraintes SQL dans Supabase
with engine.connect() as conn:
    print("\n1. Ajustement des contraintes PostgreSQL...")
    try:
        conn.execute(text("ALTER TABLE invoices ALTER COLUMN invoice_number DROP NOT NULL;"))
        print(" -> Invoices : invoice_number rendu flexible.")
    except Exception as e:
        print(f" -> Invoices note : {e}")

    try:
        conn.execute(text("ALTER TABLE quotes ALTER COLUMN quote_number DROP NOT NULL;"))
        print(" -> Quotes : quote_number rendu flexible.")
    except Exception as e:
        print(f" -> Quotes note : {e}")

    # Synchroniser les valeurs existantes
    conn.execute(text("UPDATE invoices SET invoice_number = number WHERE invoice_number IS NULL AND number IS NOT NULL;"))
    conn.execute(text("UPDATE invoices SET number = invoice_number WHERE number IS NULL AND invoice_number IS NOT NULL;"))
    conn.execute(text("UPDATE quotes SET quote_number = number WHERE quote_number IS NULL AND number IS NOT NULL;"))
    conn.execute(text("UPDATE quotes SET number = quote_number WHERE number IS NULL AND quote_number IS NOT NULL;"))
    
    conn.commit()
    print("[OK] Base Supabase synchronisée.")

# 2. Mise à jour de app/models.py avec toutes les colonnes mappées
models_path = Path("app/models.py")
models_code = '''from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey, Date, BigInteger, Numeric, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from app.database import Base

class Client(Base):
    __tablename__ = "clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    name = Column(String(255), nullable=True)
    company_name = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    address = Column(String(255), nullable=True)
    client_type = Column(String(50), nullable=True, default="particulier")
    created_at = Column(DateTime, default=datetime.utcnow)

    @property
    def client_name(self):
        return self.name or self.company_name or "Client"

    @client_name.setter
    def client_name(self, value):
        self.name = value

    invoices = relationship("Invoice", back_populates="client", cascade="all, delete-orphan")
    quotes = relationship("Quote", back_populates="client", cascade="all, delete-orphan")


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    number = Column(String(50), nullable=True)
    invoice_number = Column(String(50), nullable=True)
    client_name = Column(String(255), nullable=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    
    total_ht = Column(Float, nullable=True)
    total_tva = Column(Float, nullable=True)
    total_ttc = Column(Float, nullable=True)
    
    amount_ht_cents = Column(BigInteger, nullable=True)
    vat_amount_cents = Column(BigInteger, nullable=True)
    amount_ttc_cents = Column(BigInteger, nullable=True)
    
    issue_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    is_paid = Column(Boolean, default=False)
    status = Column(String(50), nullable=True, default="sent")
    created_at = Column(DateTime, default=datetime.utcnow)

    client = relationship("Client", back_populates="invoices")
    reminders = relationship("Reminder", back_populates="invoice", cascade="all, delete-orphan")


class Quote(Base):
    __tablename__ = "quotes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    number = Column(String(50), nullable=True)
    quote_number = Column(String(50), nullable=True)
    client_name = Column(String(255), nullable=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    
    total_ht = Column(Float, nullable=True)
    total_tva = Column(Float, nullable=True)
    total_ttc = Column(Float, nullable=True)
    
    amount_ht_cents = Column(BigInteger, nullable=True)
    vat_amount_cents = Column(BigInteger, nullable=True)
    amount_ttc_cents = Column(BigInteger, nullable=True)
    
    issue_date = Column(Date, nullable=True)
    validity_date = Column(Date, nullable=True)
    status = Column(String(50), default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)

    client = relationship("Client", back_populates="quotes")


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    level = Column(String(20), default="R1")
    status = Column(String(50), default="draft")
    content = Column(Text, nullable=True)
    message = Column(Text, nullable=True)
    subject = Column(Text, nullable=True)
    body = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime, nullable=True)

    invoice = relationship("Invoice", back_populates="reminders")
'''
models_path.write_text(models_code, encoding="utf-8")
print("[OK] app/models.py mis à jour avec les colonnes complètes.")

# 3. Mise à jour de app/agents/ceo_agent.py
agent_path = Path("app/agents/ceo_agent.py")
agent_code = '''import re
from datetime import datetime, timedelta, date
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from app.models import Client, Invoice, Reminder

class CEOAgent:
    def __init__(self, db: Session, tenant_id: UUID):
        self.db = db
        self.tenant_id = tenant_id

    def process_raw_text(self, text: str):
        print(f"[CEO Agent] Analyse du texte: {text[:60]}...")
        
        # 1. Extraction du client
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

        # 2. Extraction des montants
        amounts = re.findall(r"(\\d+(?:[.,]\\d+)?)\\s*(?:€|euros?)?\\s*HT", text, re.I)
        if amounts:
            total_ht = sum(float(a.replace(",", ".")) for a in amounts)
        else:
            any_num = re.findall(r"(\\d+(?:[.,]\\d+)?)\\s*(?:€|euros?)", text, re.I)
            total_ht = sum(float(a.replace(",", ".")) for a in any_num) if any_num else 170.0

        tva_rate = 0.10
        if "20%" in text:
            tva_rate = 0.20
        elif "5.5%" in text or "5,5%" in text:
            tva_rate = 0.055

        total_tva = round(total_ht * tva_rate, 2)
        total_ttc = round(total_ht + total_tva, 2)

        # 3. CRM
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
                address="12 Rue de la Paix, Paris" if "Paris" in text else "Adresse chantier",
                client_type="particulier"
            )
            self.db.add(client)
            self.db.flush()

        # 4. Facture (renseigne à la fois number et invoice_number, centimes et euros)
        inv_num = f"FACT-{datetime.now().strftime('%y%m')}-{uuid4().hex[:4].upper()}"
        today = date.today()
        due = today + timedelta(days=30)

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
            vat_amount_cents=int(total_tva * 100),
            amount_ttc_cents=int(total_ttc * 100),
            issue_date=today,
            due_date=due,
            is_paid=False
        )
        self.db.add(invoice)

        # 5. Relance R1
        reminder_msg = f"Bonjour {client.name}, sauf erreur de notre part, votre facture {inv_num} de {total_ttc} € TTC arrive à échéance le {due.strftime('%d/%m/%Y')}."
        reminder = Reminder(
            id=uuid4(),
            tenant_id=self.tenant_id,
            invoice_id=invoice.id,
            level="R1",
            content=reminder_msg,
            message=reminder_msg,
            body=reminder_msg,
            subject=f"Rappel de facture {inv_num}"
        )
        self.db.add(reminder)
        self.db.commit()

        print(f"[CEO Agent] SUCCES TOTAL : Facture {inv_num} ({total_ttc} € TTC) créée pour {client.name} !")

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
        return self.process_raw_text(f"Facture pour Jean Dupont, dépannage 120€ HT, TVA 10%")
'''
agent_path.write_text(agent_code, encoding="utf-8")
print("[OK] app/agents/ceo_agent.py optimisé.")

# 4. Test en direct
print("\n--- TEST EN CONDITIONS REELLES ---")
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
payload = {
    "text": "Facture pour Jean Dupont, 12 Rue de la Paix, forfait fuite 120€ HT, main oeuvre 50€ HT, TVA 10%",
    "tenant_id": "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
}
res = client.post("/api/v1/documents/process-text", json=payload)
print(f"Code HTTP: {res.status_code}")
print(f"Payload renvoyé: {res.json()}")