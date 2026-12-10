from app.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    cols = db.execute(text("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'invoices'
        ORDER BY ordinal_position
    """)).mappings().all()
    print("=== COLONNES DE LA TABLE INVOICES ===")
    for c in cols:
        print(f"- {c['column_name']} ({c['data_type']})")
finally:
    db.close()
