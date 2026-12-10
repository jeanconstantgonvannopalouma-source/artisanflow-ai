from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    cols = conn.execute(text("""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_name = 'expenses'
        ORDER BY ordinal_position;
    """)).fetchall()
    
    print("Structure de la table expenses :")
    for col in cols:
        print(f"  - {col[0]} ({col[1]}, nullable: {col[2]})")
