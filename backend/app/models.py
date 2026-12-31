from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey, Date, BigInteger, Numeric, Text, JSON
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum
from app.database import Base

class ReminderStatus(str, Enum):
    draft = "draft"
    prepared = "prepared"
    approved = "approved"
    sent = "sent"
    cancelled = "cancelled"
    pending = "pending"

class InvoiceStatus(str, Enum):
    draft = "draft"
    provisoire = "provisoire"
    sent = "sent"
    paid = "paid"
    payee = "payee"
    overdue = "overdue"
    cancelled = "cancelled"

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
    postal_code = Column(String(20), nullable=True)
    city = Column(String(100), nullable=True)
    siret = Column(String(50), nullable=True)
    notes = Column(Text, nullable=True)
    tags = Column(ARRAY(String), nullable=True, default=list)
    client_type = Column(String(50), nullable=True, default="particulier")
    verification_status = Column(String(50), nullable=True, default="verified")
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def client_name(self):
        return self.name or self.company_name or f"{self.first_name or ''} {self.last_name or ''}".strip() or "Client"

    @client_name.setter
    def client_name(self, value):
        self.name = value

    invoices = relationship("Invoice", back_populates="client", cascade="all, delete-orphan")
    quotes = relationship("Quote", back_populates="client", cascade="all, delete-orphan")
    interventions = relationship("Intervention", back_populates="client", cascade="all, delete-orphan")

class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    number = Column(String(50), nullable=True)
    invoice_number = Column(String(50), nullable=True)
    client_name = Column(String(255), nullable=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    client_phone = Column(String(50), nullable=True)
    address = Column(String(255), nullable=True)
    total_ht = Column(Float, nullable=True)
    total_tva = Column(Float, nullable=True)
    total_ttc = Column(Float, nullable=True)
    amount_ht_cents = Column(BigInteger, nullable=True)
    vat_amount_cents = Column(BigInteger, nullable=True)
    amount_ttc_cents = Column(BigInteger, nullable=True)
    amount_paid_cents = Column(BigInteger, default=0, nullable=True)
    amount_due_cents = Column(BigInteger, nullable=True)
    vat_rate = Column(Numeric, default=10.0, nullable=True)
    issue_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    is_paid = Column(Boolean, default=False)
    is_overdue = Column(Boolean, default=False)
    overdue_days = Column(BigInteger, default=0, nullable=True)
    status = Column(String(50), default="sent")
    notes = Column(Text, nullable=True)
    items = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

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
    vat_rate = Column(Numeric, default=10.0, nullable=True)
    issue_date = Column(Date, nullable=True)
    validity_date = Column(Date, nullable=True)
    status = Column(String(50), default="draft")
    notes = Column(Text, nullable=True)
    items = Column(JSON, nullable=True)
    signed_at = Column(DateTime, nullable=True)
    signature_data = Column(Text, nullable=True)
    signer_name = Column(String(255), nullable=True)
    deposit_invoice_id = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    client = relationship("Client", back_populates="quotes")

class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    level = Column(String(20), default="R1")
    status = Column(String(50), default="draft")
    recipient_email = Column(String(255), nullable=True)
    subject = Column(Text, nullable=True)
    body = Column(Text, nullable=True)
    content = Column(Text, nullable=True)
    message = Column(Text, nullable=True)
    prepared_by_agent = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime, nullable=True)

    invoice = relationship("Invoice", back_populates="reminders")

class Intervention(Base):
    __tablename__ = "interventions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    client_name = Column(String(255), nullable=True)
    client_phone = Column(String(50), nullable=True)
    address = Column(String(255), nullable=True)
    title = Column(String(255), nullable=True)
    intervention_type = Column(String(100), nullable=True)
    scheduled_date = Column(Date, nullable=True)
    scheduled_time = Column(String(20), nullable=True)
    status = Column(String(50), default="scheduled")
    notes = Column(Text, nullable=True)
    quote_id = Column(UUID(as_uuid=True), nullable=True)
    invoice_id = Column(UUID(as_uuid=True), nullable=True)
    before_photos = Column(JSON, nullable=True)
    after_photos = Column(JSON, nullable=True)
    signature_data = Column(Text, nullable=True)
    signer_name = Column(String(255), nullable=True)
    signed_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    client = relationship("Client", back_populates="interventions")
