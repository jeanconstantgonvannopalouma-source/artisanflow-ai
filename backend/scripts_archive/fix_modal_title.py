import os

frontend_dir = os.path.join("..", "frontend", "src", "components")
if not os.path.exists(frontend_dir):
    frontend_dir = os.path.join("frontend", "src", "components")

quotes_path = os.path.join(frontend_dir, "QuotesTable.tsx")

with open(quotes_path, "r", encoding="utf-8") as f:
    content = f.read()

# Remplacement du titre en dur par un titre propre et professionnel
content = content.replace(
    '<h3 className="font-bold text-base">Nouveau Devis Express - Marc Plomberie</h3>',
    '<h3 className="font-bold text-base flex items-center gap-2"><span>Nouveau Devis Express</span><span className="text-[10px] bg-blue-500/20 text-blue-300 border border-blue-400/30 px-2 py-0.5 rounded font-normal">Chiffrage Chantier</span></h3>'
)

# Nettoyer également le sous-titre
content = content.replace(
    'Ajoutez des prestations depuis votre catalogue et contrôlez votre marge nette en direct.',
    'Sélectionnez les ouvrages du catalogue, ajustez les quantités et validez le devis instantanément.'
)

with open(quotes_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Titre nettoyé avec succès dans QuotesTable.tsx !")
