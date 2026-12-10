import os

for fname in ["documents.py", "reminders.py", "accounting.py"]:
    fpath = os.path.join("app", "routers", fname)
    if os.path.exists(fpath):
        with open(fpath, "r", encoding="utf-8") as f:
            print(f"=== {fname} ===")
            print(f.read()[:500]) # Afficher les 500 premiers caracteres
            print("\n")
    else:
        print(f"Fichier {fname} non trouve.")
