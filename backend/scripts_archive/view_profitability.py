import os

prof_path = os.path.join("app", "routers", "profitability.py")
if os.path.exists(prof_path):
    with open(prof_path, "r", encoding="utf-8") as f:
        print(f.read())
else:
    print("profitability.py n'existe pas encore.")
