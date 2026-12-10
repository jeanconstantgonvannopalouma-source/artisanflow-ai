with open("app/services/pdf_generator.py", "r", encoding="utf-8") as f:
    content = f.read()
    idx = content.find("def generate_french_invoice_pdf")
    if idx != -1:
        print(content[idx:idx+800])
    else:
        print("def generate_french_invoice_pdf non trouve !")
