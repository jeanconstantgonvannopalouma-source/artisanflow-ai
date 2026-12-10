from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    cols = conn.execute(text("""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_name = 'interventions'
        ORDER BY ordinal_position;
    """)).fetchall()
    
    print("Structure de la table interventions :")
    for col in cols:
        print(f"  - {col[0]} ({col[1]}, nullable: {col[2]})")
