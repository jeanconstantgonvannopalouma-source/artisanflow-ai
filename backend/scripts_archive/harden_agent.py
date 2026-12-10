import os

agent_path = os.path.join("app", "agents", "ceo_agent.py")
if not os.path.exists(agent_path):
    print(f"Fichier {agent_path} non trouvé depuis ce dossier.")
    exit(1)

with open(agent_path, "r", encoding="utf-8") as f:
    code = f.read()

# Remplacement de la méthode process_raw_text pour interdire le vide et les hallucinations
hardening_code = '''
    def process_raw_text(self, text: str, tenant_id: str, db: Session):
        text_clean = text.strip()
        
        # 1. Garde-fou Anti-Silence / Anti-Vide
        if not text_clean or len(text_clean) < 10:
            return {
                "status": "error",
                "message": "Aucun contenu audio ou texte significatif détecté. Veuillez dicter clairement votre demande."
            }
        
        # 2. Vérifier si le texte ressemble à une instruction métier
        keywords = ["facture", "devis", "euro", "€", "pose", "remplacement", "client", "pour", "ht", "ttc"]
        has_business_intent = any(kw in text_clean.lower() for kw in keywords)
        
        if not has_business_intent and len(text_clean.split()) < 4:
            return {
                "status": "error",
                "message": "Instruction trop imprécise. Précisez au moins un client, un service ou un montant (ex: 'Facture Dupont 300€')."
            }
'''

print("Sécurisation du backend anti-hallucination...")
