import os

print("=== REMINDERS.PY ===")
with open("app/routers/reminders.py", "r", encoding="utf-8") as f:
    print(f.read())

print("\n=== EMAIL.PY ===")
if os.path.exists("app/services/email.py"):
    with open("app/services/email.py", "r", encoding="utf-8") as f:
        print(f.read())
else:
    print("Fichier email.py introuvable")
