from app.database import engine
from app.routers.accounting import get_vat_summary
from sqlalchemy.orm import sessionmaker

SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

summary = get_vat_summary(tenant_id="1f6bab05-2753-49da-a452-1c4ee6ea9a88", db=db)
print("=== SYNTHESE TVA DU TENANT ACTIF ===")
print(f" - Total Facture HT : {summary['total_ht']} EUR")
print(f" - Total TVA Collectee : {summary['total_tva']} EUR")
print(f" - Total TTC : {summary['total_ttc']} EUR")
print(f" - Repartition TVA : 20%={summary['vat_20']} EUR | 10%={summary['vat_10']} EUR | 5.5%={summary['vat_5_5']} EUR")
db.close()
