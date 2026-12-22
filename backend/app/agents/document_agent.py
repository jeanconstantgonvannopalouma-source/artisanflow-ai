import re

class DocumentAgent:
    """Agent specialise dans l'analyse de documents (Factures fournisseurs, Devis, Fiches chantiers)"""
    
    def process_file_content(self, text_content: str):
        text_upper = text_content.upper()
        
        # Detection des negociants et quincailleries pros du batiment
        suppliers = [
            "CEDEO", "POINT.P", "POINT P", "REXEL", "LA PLATEFORME DU BATIMENT", 
            "LEROY MERLIN", "CASTORAMA", "BOMPARD", "TERSONO", "RICHARDSON", "MANOMANO"
        ]
        detected_supplier = "Fournisseur Materiel"
        for s in suppliers:
            if s in text_upper:
                detected_supplier = s
                break
        
        # Extraction du montant TTC
        amount_match = re.search(r"(?:TOTAL|NET|TTC|PAYER|MONTANT)\s*[:=]?\s*([0-9\s]+[,.][0-9]{2})", text_upper)
        amount = 0.0
        if amount_match:
            raw_str = amount_match.group(1).replace(" ", "").replace(",", ".")
            try:
                amount = float(raw_str)
            except ValueError:
                amount = 0.0
            
        return {
            "type": "supplier_invoice" if (amount > 0 or detected_supplier != "Fournisseur Materiel") else "general_doc",
            "supplier": detected_supplier,
            "amount_ttc": amount,
            "amount_ht": round(amount / 1.20, 2) if amount > 0 else 0.0,
            "confidence": 0.95,
            "summary": f"Facture d'achat {detected_supplier} de {amount:.2f} EUR TTC"
        }

def run_document_agent(text: str) -> dict:
    """Adaptateur de compatibilite avec l'orchestrateur."""
    if not isinstance(text, str):
        raise TypeError("Le contenu doit etre une chaine de caracteres.")

    if not text.strip():
        raise ValueError("Impossible d'analyser un document vide.")

    agent = DocumentAgent()
    result = agent.process_file_content(text)

    if not isinstance(result, dict):
        raise TypeError("DocumentAgent doit retourner un dictionnaire.")

    return result
