from app.main import app

print("--- VERIFICATION DES ROUTES OFFICIELLES ---")
for r in app.routes:
    if hasattr(r, "path"):
        for target in ["catalog", "interventions", "quotes", "settings"]:
            if target in r.path and ("GET" in getattr(r, "methods", set()) or "POST" in getattr(r, "methods", set())):
                methods = ",".join(getattr(r, "methods", []))
                print(f"  {methods:12} {r.path}")
                break
