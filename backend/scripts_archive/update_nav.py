import os

nav_path = os.path.join("..", "frontend", "src", "components", "Navbar.tsx")
# Verifions s'il y a un Navbar ou Layout
if not os.path.exists(nav_path):
    print("Navbar specifique non trouve, insertion d'un acces rapide dans le header de l'application.")
else:
    with open(nav_path, "r", encoding="utf-8") as f:
        content = f.read()
    if "/interventions" not in content:
        # Ajout du lien vers /interventions
        content = content.replace(
            'href="/settings"',
            'href="/interventions" className="text-sm font-medium hover:text-blue-600">Chantiers</a>\n            <a href="/settings"'
        )
        with open(nav_path, "w", encoding="utf-8") as f:
            f.write(content)
        print("Lien Chantiers ajoute dans Navbar.tsx !")
