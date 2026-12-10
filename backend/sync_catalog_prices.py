from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    rows = conn.execute(text("""
        SELECT id, reference, title, price_ht, unit_price_ht, cost_ht, vat_rate 
        FROM catalog_items
        ORDER BY title;
    """)).mappings().all()
    
    print("Articles en base Supabase :")
    for r in rows:
        print(f" - {r['title']} : price_ht={r['price_ht']}, unit_price_ht={r['unit_price_ht']}, cost_ht={r['cost_ht']}")
        
    # Synchronisation des prix non nuls
    conn.execute(text("""
        UPDATE catalog_items 
        SET unit_price_ht = COALESCE(NULLIF(unit_price_ht, 0), NULLIF(price_ht, 0), 120.0),
            price_ht = COALESCE(NULLIF(price_ht, 0), NULLIF(unit_price_ht, 0), 120.0),
            cost_ht = COALESCE(NULLIF(cost_ht, 0), 45.0)
        WHERE (unit_price_ht IS NULL OR unit_price_ht = 0) AND (price_ht IS NULL OR price_ht = 0);
    """))
    
    # Mettre à jour des prix réalistes pour les équipements BTP standards
    conn.execute(text("""
        UPDATE catalog_items SET unit_price_ht = 850.0, price_ht = 850.0, cost_ht = 480.0 WHERE title ILIKE '%chauffe-eau%';
        UPDATE catalog_items SET unit_price_ht = 145.0, price_ht = 145.0, cost_ht = 48.0 WHERE title ILIKE '%groupe de sécurité%';
        UPDATE catalog_items SET unit_price_ht = 160.0, price_ht = 160.0, cost_ht = 55.0 WHERE title ILIKE '%chasse%';
        UPDATE catalog_items SET unit_price_ht = 65.0, price_ht = 65.0, cost_ht = 25.0 WHERE title ILIKE '%heure de main%';
    """))
    conn.commit()
    print("\n✅ Prix du catalogue synchronisés avec succès !")
