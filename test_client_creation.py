import os
os.environ["DATABASE_URL"] = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"

from app.database import SessionLocal
from app.models import Client
from app.routers.clients import ClientCreatePayload, create_client

db = SessionLocal()
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

try:
    payload = ClientCreatePayload(
        name="Jean Constant GONVANNO PALOUMA Test",
        client_type="particulier",
        email="j.gonvannopalouma@elisa-aerospace.fr",
        phone="0620078193",
        address="55 rue d'isle, Saint Quentin",
        postal_code="02100",
        city="Saint-Quentin",
        notes="Client test créé par l'OS BTP",
        tags=["vip", "renovation"]
    )
    res = create_client(payload=payload, tenant_id=tenant_id, db=db)
    print("SUCCESS via router create_client:", res)
    
    # Nettoyage du client de test
    db.query(Client).filter(Client.id == res["client_id"]).delete()
    db.commit()
    print("Test client cleaned up successfully.")
except Exception as e:
    import traceback
    traceback.print_exc()
finally:
    db.close()
