import os
import re

routers_dir = os.path.join("app", "routers")

print("Inspection des prefixes dans app/routers :")
for f in os.listdir(routers_dir):
    if f.endswith(".py") and f != "__init__.py":
        fpath = os.path.join(routers_dir, f)
        with open(fpath, "r", encoding="utf-8") as file:
            content = file.read()
            match = re.search(r'APIRouter\((.*?)\)', content, re.DOTALL)
            prefix = "Inconnu"
            if match:
                p_match = re.search(r'prefix=["\'](.*?)["\']', match.group(1))
                if p_match:
                    prefix = p_match.group(1)
            print(f"  - {f:20} -> prefix={prefix}")
