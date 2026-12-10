import os

for comp in ["AccountingExport.tsx", "VatSummaryCard.tsx"]:
    path = os.path.join("..", "frontend", "src", "components", comp)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            print(f"=== {comp} ===")
            print(f.read()[:600])
            print("\n")
