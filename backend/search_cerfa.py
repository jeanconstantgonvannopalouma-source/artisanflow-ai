import os

print("Recherche de 'cerfa' dans le backend...")
found = False
for root, dirs, files in os.walk("app"):
    for f in files:
        if f.endswith(".py"):
            path = os.path.join(root, f)
            with open(path, "r", encoding="utf-8", errors="ignore") as file:
                if "cerfa" in file.read().lower():
                    print(f"Trouve dans : {path}")
                    found = True
if not found:
    print("Aucune mention de 'cerfa' pour le moment.")
