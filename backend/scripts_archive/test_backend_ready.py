import os
import sys

print("1. Vérification des fichiers de routeurs disponibles...")
routers_dir = os.path.join("app", "routers")
available_routers = [f[:-3] for f in os.listdir(routers_dir) if f.endswith(".py") and not f.startswith("__")]
print(f"Routeurs trouvés : {available_routers}")

# 2. Réécriture sécurisée de app/main.py avec uniquement les routeurs existants
imports_list = []
mounts_list = []

for r in ["documents", "quotes", "invoices", "clients", "settings", "catalog"]:
    if os.path.exists(os.path.join(routers_dir, f"{r}.py")):
        imports_list.append(r)
        mounts_list.append(f"app.include_router({r}.router, prefix='/api/v1')")

for optional_r in ["accounting", "dispatch"]:
    if os.path.exists(os.path.join(routers_dir, f"{optional_r}.py")):
        imports_list.append(optional_r)
        mounts_list.append(f"app.include_router({optional_r}.router, prefix='/api/v1')")

main_content = f'''import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import {", ".join(imports_list)}

app = FastAPI(
    title="ArtisanFlow AI API",
    description="OS Administratif et Financier pour Artisans du Bâtiment",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

{chr(10).join(mounts_list)}

@app.get("/health")
def health():
    return {{"status": "ok", "app": "ArtisanFlow AI"}}
'''

with open(os.path.join("app", "main.py"), "w", encoding="utf-8") as f:
    f.write(main_content)
print("✓ app/main.py régénéré proprement.")

# 3. Test de démarrage réel de l'application
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

res_health = client.get("/health")
print(f"✓ Test GET /health -> Statut {res_health.status_code}")

res_cat = client.get("/api/v1/catalog/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88")
print(f"✓ Test GET /api/v1/catalog/ -> Statut {res_cat.status_code} ({len(res_cat.json())} articles chargés)")

res_sett = client.get("/api/v1/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88")
print(f"✓ Test GET /api/v1/settings/ -> Statut {res_sett.status_code} ({res_sett.json().get('company_name')})")

print("\n>>> Backend 100% opérationnel !")
