from app.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    rows = db.execute(text("""
        SELECT reference, title, unit_price_ht, vat_rate 
        FROM catalog_items 
        WHERE tenant_id = '1f6bab05-2753-49da-a452-1c4ee6ea9a88' OR tenant_id IS NULL
    """)).mappings().all()
    print("=== ARTICLES DU CATALOGUE EN BASE ===")
    for r in rows:
        print(f"[{r['reference']}] {r['title']} -> {r['unit_price_ht']} EUR HT (TVA {r['vat_rate']}%)")
finally:
    db.close()
