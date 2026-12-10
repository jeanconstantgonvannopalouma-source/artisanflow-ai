import os

frontend_dir = os.path.join("..", "frontend", "src")
print("Fichiers trouves dans frontend/src :")
for root, dirs, files in os.walk(frontend_dir):
    for f in files:
        if f.endswith((".tsx", ".ts")):
            rel = os.path.relpath(os.path.join(root, f), frontend_dir)
            print(f"  - {rel}")
