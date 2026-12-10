import os

for comp in ["RemindersList.tsx", "RemindersQueue.tsx", "ClientsDirectory.tsx", "InvoicesTable.tsx"]:
    path = os.path.join("..", "frontend", "src", "components", comp)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            print(f"=== {comp} ({len(f.readlines())} lignes) ===")
    else:
        print(f"Fichier {comp} non trouvé.")
