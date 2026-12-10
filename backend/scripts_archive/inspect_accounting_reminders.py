import os

for fname in ["accounting.py", "reminders.py"]:
    fpath = os.path.join("app", "routers", fname)
    with open(fpath, "r", encoding="utf-8") as f:
        print(f"=== {fname} ===")
        print(f.read())
        print("\n")
