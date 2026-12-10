import os
import re

for fname in ["invoices.py", "quotes.py"]:
    fpath = os.path.join("app", "routers", fname)
    with open(fpath, "r", encoding="utf-8") as f:
        content = f.read()
        print(f"=== Endpoints dans {fname} ===")
        for match in re.finditer(r'@router\.(get|post)\(["\'](.*?)["\']', content):
            print(f"  {match.group(1).upper():4} {match.group(2)}")
