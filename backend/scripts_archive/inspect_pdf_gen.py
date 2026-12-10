with open("app/services/pdf_generator.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
    print(f"Total lignes dans pdf_generator.py : {len(lines)}")
    # Afficher les fonctions definies
    for line in lines:
        if line.strip().startswith("def ") or "cerfa" in line.lower():
            print(f"  {line.strip()}")
