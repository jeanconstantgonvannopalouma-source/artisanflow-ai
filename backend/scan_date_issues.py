import os
import re

frontend_src = os.path.join("..", "frontend", "src")
found_issues = []

for root, dirs, files in os.walk(frontend_src):
    for f in files:
        if f.endswith(".tsx"):
            fpath = os.path.join(root, f)
            with open(fpath, "r", encoding="utf-8", errors="ignore") as file:
                lines = file.readlines()
                for i, line in enumerate(lines):
                    if "useState(" in line and "new Date(" in line:
                        found_issues.append((fpath, i + 1, line.strip()))

if found_issues:
    print("Autres occurrences a securiser :")
    for path, line_no, text in found_issues:
        print(f"  {path}:{line_no} -> {text}")
else:
    print("Aucun autre composant n'utilise new Date() directement dans useState. Tout est propre !")
