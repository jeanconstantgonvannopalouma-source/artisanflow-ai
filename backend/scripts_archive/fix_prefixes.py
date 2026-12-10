import os

catalog_file = os.path.join("app", "routers", "catalog.py")
interventions_file = os.path.join("app", "routers", "interventions.py")

with open(catalog_file, "r", encoding="utf-8") as f:
    content = f.read()
content = content.replace('prefix="/api/v1/catalog"', 'prefix="/catalog"')
with open(catalog_file, "w", encoding="utf-8") as f:
    f.write(content)
print("catalog.py corrige : prefix='/catalog'")

with open(interventions_file, "r", encoding="utf-8") as f:
    content = f.read()
content = content.replace('prefix="/api/v1/interventions"', 'prefix="/interventions"')
with open(interventions_file, "w", encoding="utf-8") as f:
    f.write(content)
print("interventions.py corrige : prefix='/interventions'")
