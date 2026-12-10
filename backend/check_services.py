import os

print("--- VERIFICATION DES SERVICES PDF & EMAIL ---")

pdf_path = os.path.join("app", "services", "pdf_generator.py")
if os.path.exists(pdf_path):
    with open(pdf_path, "r", encoding="utf-8") as f:
        content = f.read()
        print(f"generate_invoice_pdf present : {'generate_invoice_pdf' in content}")
        print(f"generate_french_invoice_pdf present : {'generate_french_invoice_pdf' in content}")
else:
    print("pdf_generator.py introuvable")

email_path = os.path.join("app", "services", "email.py")
if os.path.exists(email_path):
    with open(email_path, "r", encoding="utf-8") as f:
        print("Fichier email.py present")
else:
    print("email.py n'existe pas encore ou porte un autre nom")
