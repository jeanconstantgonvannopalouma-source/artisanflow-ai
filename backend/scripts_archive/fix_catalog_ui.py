import os
import re

component_path = os.path.join("..", "frontend", "src", "components", "CatalogManager.tsx")

if os.path.exists(component_path):
    with open(component_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Remplacer item.margin_euro.toFixed(...) par (item.margin_euro ?? ((item.price_ht ?? 0) - (item.cost_ht ?? 0))).toFixed(...)
    content = content.replace(
        "item.margin_euro.toFixed(",
        "(item.margin_euro ?? ((item.price_ht ?? item.unit_price_ht ?? 0) - (item.cost_ht ?? 0))).toFixed("
    )
    
    # Remplacer item.price_ht.toFixed par (item.price_ht ?? item.unit_price_ht ?? 0).toFixed
    content = content.replace("item.price_ht.toFixed(", "(item.price_ht ?? item.unit_price_ht ?? 0).toFixed(")
    
    # Remplacer item.cost_ht.toFixed par (item.cost_ht ?? 0).toFixed
    content = content.replace("item.cost_ht.toFixed(", "(item.cost_ht ?? 0).toFixed(")

    # Remplacer item.margin_rate par fallback
    content = content.replace("{item.margin_rate}%", "{item.margin_rate ?? 0}%")

    with open(component_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("CatalogManager.tsx securise avec succes !")
else:
    print(f"Fichier non trouve: {component_path}")
