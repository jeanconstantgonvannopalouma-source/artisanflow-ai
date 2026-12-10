from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    cols = conn.execute(text("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'invoices'
        ORDER BY ordinal_position;
    """)).fetchall()
    
    print("Colonnes table invoices :")
    for c in cols:
        print(f"  - {c[0]} ({c[1]})")
