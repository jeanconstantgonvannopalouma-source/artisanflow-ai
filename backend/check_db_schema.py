from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    # Verifier les tables existantes
    res = conn.execute(text("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)).fetchall()
    
    tables = [r[0] for r in res]
    print("Tables detectees en base Supabase :")
    for t in tables:
        print(f" - {t}")

