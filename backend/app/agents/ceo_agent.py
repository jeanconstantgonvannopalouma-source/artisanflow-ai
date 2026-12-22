import re
from typing import List, Dict, Any

class CEOAgent:
    """Agent orchestrateur intelligent BTP avec tolerance phonetique et fautes de frappe"""

    def analyze_field_notes(self, text_input: str, catalog_items: List[Dict[str, Any]] = None, company_info: Any = None, **kwargs) -> Dict[str, Any]:
        if not text_input or len(text_input.strip()) < 3:
            return {"error": "Texte trop court"}

        clean_text = text_input.strip()
        lower = clean_text.lower()

        # 1. Extraction intelligente du nom de client
        client_name = "Client Particulier"
        client_match = re.search(r"(?:chez|client|madame|monsieur|m\.|mme|pour|de)\s+([a-zA-Z\u00C0-\u00FF]+(?:\s+[a-zA-Z\u00C0-\u00FF]+)?)", clean_text, re.IGNORECASE)
        if client_match:
            cand = client_match.group(1).strip()
            # Ignorer les mots d'action comme "remplacer", "faire", "tout"
            if not any(w in cand.lower() for w in ["remplac", "faire", "tout", "tous", "chauffe", "chauf", "au", "le", "la"]):
                client_name = cand.title()

        # 2. Extraction d'adresse
        address = ""
        address_match = re.search(r"(?:au|Ã |rue|avenue|boulevard|allee|impasse|chemin)\s+([0-9]{1,4}\s+(?:rue|avenue|bd|allee|impasse)?\s*[A-Z\u00C0-\u00FFa-z'\-]+(?:\s+[A-Z\u00C0-\u00FFa-z'\-]+)?)", clean_text, re.IGNORECASE)
        if address_match:
            address = address_match.group(0).strip()

        # 3. Mappage tolerant aux fautes avec le Catalogue
        detected_items = []
        if catalog_items:
            for item in catalog_items:
                t_lower = item.get("title", "").lower()
                matched = False
                qty = 1.0

                # Detection Chauffe-eau / Ballon (avec fautes: chauf eau, chaufe, atlantic, cumulus, steatite...)
                if any(w in t_lower for w in ["chauffe-eau", "ballon"]):
                    if any(w in lower for w in ["chauf eau", "chaufe eau", "chauffe-eau", "chauffe eau", "ballon", "cumulus", "atlantic", "steatite"]):
                        matched = True

                # Detection Groupe de securite
                elif "groupe de securite" in t_lower:
                    if any(w in lower for w in ["groupe de securite", "groupe securite", "groupe", "siphon"]):
                        matched = True

                # Detection Electricite / Circuit / Tableau
                elif any(w in t_lower for w in ["electrique", "tableau", "circuit"]):
                    if any(w in lower for w in ["electric", "electrique", "circuit", "tableau", "disjoncteur"]):
                        matched = True

                # Detection Main d'Å“uvre
                elif any(w in t_lower for w in ["main d'Å“uvre", "main d'oeuvre", "pose"]):
                    if any(w in lower for w in ["main d'oeuvre", "main d'Å“uvre", "heure", "h de", "pose"]):
                        matched = True
                        # Detection de la quantite d'heures (ex: 3 H, 2 heures, etc.)
                        h_match = re.search(r"([0-9]+)\s*(?:h|heures?)\s*(?:de\s+main)?", lower)
                        if h_match:
                            try:
                                qty = float(h_match.group(1))
                            except Exception:
                                qty = 1.0

                # Detection Recherche de fuite
                elif "fuite" in t_lower:
                    if any(w in lower for w in ["fuite", "camera", "infrarouge", "degat"]):
                        matched = True

                # Detection Robinetterie / Mitigeur
                elif any(w in t_lower for w in ["robinet", "mitigeur"]):
                    if any(w in lower for w in ["robinet", "mitigeur", "grohe", "evier", "lavabo"]):
                        matched = True

                # Detection Debouchage
                elif "debouchage" in t_lower:
                    if any(w in lower for w in ["debouchage", "debouchage", "furet", "engorg"]):
                        matched = True

                if matched:
                    unit_p = float(item.get("price_ht", 0.0))
                    cost_p = float(item.get("cost_ht", 0.0))
                    vat = float(item.get("vat_rate", 10.0))
                    detected_items.append({
                        "reference": item.get("reference", ""),
                        "title": item.get("title", ""),
                        "description": item.get("description", ""),
                        "unit": item.get("unit", "u"),
                        "quantity": qty,
                        "unit_price_ht": unit_p,
                        "cost_ht": cost_p,
                        "vat_rate": vat,
                        "line_total_ht": round(qty * unit_p, 2)
                    })

        # Dedoublonnage
        unique_items = []
        seen = set()
        for it in detected_items:
            if it["title"] not in seen:
                seen.add(it["title"])
                unique_items.append(it)

        # Si rien n'a ete trouve, ajouter forfait
        if not unique_items:
            unique_items.append({
                "reference": "PREST-FORFAIT",
                "title": "Travaux et reparations sur site",
                "description": clean_text,
                "unit": "forfait",
                "quantity": 1.0,
                "unit_price_ht": 250.0,
                "cost_ht": 90.0,
                "vat_rate": 10.0,
                "line_total_ht": 250.0
            })

        total_ht = sum(it["line_total_ht"] for it in unique_items)
        total_tva = sum(it["line_total_ht"] * (it["vat_rate"] / 100.0) for it in unique_items)
        total_ttc = total_ht + total_tva
        total_cost = sum(it["quantity"] * it.get("cost_ht", 0.0) for it in unique_items)
        margin_euro = total_ht - total_cost
        margin_rate = round((margin_euro / total_ht) * 100) if total_ht > 0 else 0

        return {
            "status": "success",
            "transcription": clean_text,
            "client_name": client_name,
            "address": address or "Sur site",
            "items": unique_items,
            "total_ht": round(total_ht, 2),
            "total_tva": round(total_tva, 2),
            "total_ttc": round(total_ttc, 2),
            "estimated_cost_ht": round(total_cost, 2),
            "estimated_margin_euro": round(margin_euro, 2),
            "estimated_margin_rate": margin_rate,
            "summary": f"{len(unique_items)} prestation(s) pour {client_name} - {total_ttc:.2f} â‚¬ TTC"
        }

