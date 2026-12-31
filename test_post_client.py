import os
os.environ["DATABASE_URL"] = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"

from app.database import SessionLocal
from app.models import Client
import uuid

db = SessionLocal()
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

try:
    new_c = Client(
        tenant_id=tenant_id,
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
    db.add(new_c)
    db.commit()
    db.refresh(new_c)
    print("SUCCESS: Client created with ID:", new_c.id)
except Exception as e:
    import traceback
    traceback.print_exc()
finally:
    db.close()
