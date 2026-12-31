import os
os.environ["DATABASE_URL"] = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"

from sqlalchemy import Column, String, Boolean, DateTime, Text, create_engine
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import declarative_base, sessionmaker
import uuid
from datetime import datetime

Base = declarative_base()

class ClientTest(Base):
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
    tags = Column(ARRAY(String), nullable=True)
    client_type = Column(String(50), nullable=True, default="particulier")
    verification_status = Column(String(50), nullable=True, default="verified")
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

engine = create_engine(os.environ["DATABASE_URL"])
Session = sessionmaker(bind=engine)
db = Session()

try:
    c = ClientTest(
        tenant_id=uuid.UUID("1f6bab05-2753-49da-a452-1c4ee6ea9a88"),
        name="Jean Constant GONVANNO PALOUMA",
        client_type="particulier",
        email="j.gonvannopalouma@elisa-aerospace.fr",
        phone="0620078193",
        address="55 rue d'isle, Saint Quentin, 55 rue d'isle",
        postal_code="02100",
        city="Saint-Quentin",
        notes="",
        tags=[]
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    print("SUCCESS: Client created with ID:", c.id, "Name:", c.name)
except Exception as e:
    import traceback
    traceback.print_exc()
finally:
    db.close()
