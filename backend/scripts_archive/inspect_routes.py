from app.main import app

print("--- TOUTES LES ROUTES ENREGISTREES DANS FASTAPI ---")
catalog_routes = []
for route in app.routes:
    if hasattr(route, "path"):
        methods = getattr(route, "methods", None)
        methods_str = ",".join(methods) if methods else ""
        if "catalog" in route.path:
            catalog_routes.append(f"{methods_str:10} {route.path}")

if catalog_routes:
    print("Routes Catalog trouvees :")
    for r in catalog_routes:
        print(f"  {r}")
else:
    print("AUCUNE route 'catalog' n'est enregistree dans FastAPI !")

