with open("../frontend/src/components/InvoicesTable.tsx", "r", encoding="utf-8") as f:
    content = f.read()
    print("Contenu InvoicesTable.tsx (actions et cerfa) :")
    for line in content.splitlines():
        if any(w in line.lower() for w in ["cerfa", "pdf", "pay", "action", "button"]):
            print(f"  {line.strip()}")
