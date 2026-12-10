import os
import re

KEYWORDS = [
    "Marc",
    "Plomberie",
    "894 561 230",
    "SMABTP",
    "124 Avenue",
    "06 12 34 56 78",
    "ChIJN1t_tDeuEmsRUsoyG83frY4"
]

EXCLUDE_DIRS = {"venv", ".git", ".next", "node_modules", "__pycache__"}
EXCLUDE_FILES = {"audit_code.py", "install_", "update_"}

base_dir = "."
parent_dir = ".."

print("=" * 70)
print("🔍 SCAN GLOBAL D'AUDIT : RECHERCHE DES VALEURS CODÉES EN DUR")
print("=" * 70)

found_total = 0

def scan_folder(folder_path):
    global found_total
    for root, dirs, files in os.walk(folder_path):
        # Exclure dossiers de build et venv
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        
        for file in files:
            if any(file.startswith(p) for p in EXCLUDE_FILES):
                continue
            if not file.endswith((".py", ".tsx", ".ts", ".jsx", ".js", ".json", ".html")):
                continue
                
            file_path = os.path.join(root, file)
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line_no, line in enumerate(f, 1):
                        for kw in KEYWORDS:
                            if kw.lower() in line.lower():
                                print(f"📁 {file_path}:{line_no}")
                                print(f"   -> Trouvé: '{kw}' | Ligne: {line.strip()[:85]}")
                                found_total += 1
            except Exception as e:
                pass

print("\nAnalyse du Backend...")
scan_folder(".")

if os.path.exists("../frontend"):
    print("\nAnalyse du Frontend...")
    scan_folder("../frontend")

print("\n" + "=" * 70)
print(f"📊 RÉSULTAT DE L'AUDIT : {found_total} occurrence(s) personnalisée(s) identifiée(s).")
print("=" * 70)
