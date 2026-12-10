import os

ceo_agent_path = os.path.join("app", "agents", "ceo_agent.py")

code = '''import re
from typing import List, Dict, Any, Optional

class CEOAgent:
    """
    Agent IA BTP de haute précision :
    - Élimination des faux positifs (stop-words BTP)
    - Priorité 1 : Prix dicté oralement
    - Priorité 2 : Catalogue personnel de l'artisan
    - Priorité 3 : Taux horaire configuré
    """

    STOP_WORDS = {
        "remplacement", "remplacer", "pose", "poser", "fourniture", "fournir",
        "installation", "installer", "forfait", "travaux", "chantier", "neuf",
        "devis", "pour", "chez", "avec", "dans", "qualifie", "qualifié", "heures", "heure"
    }

    def analyze_field_notes(
        self,
        text_input: str,
        catalog_items: Optional[List[Dict[str, Any]]] = None,
        company_settings: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        if not text_input or len(text_input.strip()) < 3:
            return {"error": "Texte trop court"}

        clean_text = text_input.strip()
        lower = clean_text.lower()
        settings = company_settings or {}
        
        artisan_hourly_rate = float(settings.get("hourly_rate_ht") or 65.0)

        # 1. Extraction Client
        client_name = "Client Particulier"
        client_match = re.search(
            r"(?:chez|client|madame|monsieur|m\.|mme|pour|de)\s+([A-ZÀ-ÿa-z]+(?:\s+[A-ZÀ-ÿa-z]+)?)",
            clean_text,
            re.IGNORECASE
        )
        if client_match:
            cand = client_match.group(1).strip()
            if not any(w in cand.lower() for w in ["remplac", "faire", "tout", "tous", "chauffe", "chauf", "au", "le", "la", "devis", "pose"]):
                client_name = cand.title()

        # 2. Extraction Téléphone
        client_phone = ""
        phone_match = re.search(r"(?:0|\+33\s?)[1-9](?:[\s.-]?[0-9]{2}){4}", clean_text)
        if phone_match:
            client_phone = phone_match.group(0).strip()

        # 3. Extraction Adresse
        address = ""
        address_match = re.search(
            r"(?:au|à|rue|avenue|boulevard|allée|impasse|chemin)\s+([0-9]{1,4}\s+(?:rue|avenue|bd|boulevard|allée|impasse|chemin)?\s*[A-ZÀ-ÿa-z'\-]+(?:\s+[A-ZÀ-ÿa-z'\-]+)*(?:\s+[0-9]{5})?(?:\s+[A-ZÀ-ÿa-z]+)?)",
            clean_text,
            re.IGNORECASE
        )
        if address_match:
            address = address_match.group(0).strip()

        detected_items = []
        labor_detected = False

        # 4. Détection Main d'Œuvre / Heures
        h_match = re.search(r"([0-9]+(?:[\.,][0-9]+)?)\s*(?:h|heures?|heure)\s*(?:de\s+main(?:\s+d['’]oe?uvre)?)?", lower)
        if h_match or any(w in lower for w in ["main d'oeuvre", "main d'œuvre", "temps de pose"]):
            labor_detected = True
            hours = float(h_match.group(1).replace(",", ".")) if h_match else 2.0
            
            # Priorité 1 : Prix oral MO
            oral_mo_match = re.search(r"(?:main\s*d['’]oe?uvre|mo|pose)\s*(?:à|pour|de)?\s*([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€|euros?)", lower)
            unit_price = float(oral_mo_match.group(1).replace(",", ".")) if oral_mo_match else artisan_hourly_rate
            cost_ht = round(unit_price * 0.35, 2)

            detected_items.append({
                "reference": "MO-QUALIF",
                "title": "Main d'œuvre qualifiée & Pose",
                "description": f"Intervention de {hours} heure(s) au tarif horaire de {unit_price:.2f} € HT",
                "unit": "h",
                "quantity": hours,
                "unit_price_ht": unit_price,
                "cost_ht": cost_ht,
                "vat_rate": 10.0,
                "line_total_ht": round(hours * unit_price, 2)
            })

        # 5. Mappage sélectif du Catalogue (Matériaux & Équipements)
        if catalog_items:
            for item in catalog_items:
                t_lower = item.get("title", "").lower()
                
                # Ignorer les lignes de MO du catalogue si la MO a déjà été calculée sur mesure
                if labor_detected and any(w in t_lower for w in ["main d'œuvre", "main d'oeuvre", "heure de main"]):
                    continue

                matched = False
                qty = 1.0

                # Détection spécifique par famille de métier
                if any(w in t_lower for w in ["chauffe-eau", "ballon", "cumulus"]):
                    if any(w in lower for w in ["chauf eau", "chaufe eau", "chauffe-eau", "chauffe eau", "ballon", "cumulus", "atlantic", "stéatite", "thermodynamique"]):
                        matched = True
                elif "groupe de sécurité" in t_lower:
                    if any(w in lower for w in ["groupe de sécurité", "groupe sécurité", "groupe"]):
                        matched = True
                elif any(w in t_lower for w in ["chasse d'eau", "flotteur", "mécanisme"]):
                    if any(w in lower for w in ["chasse d'eau", "chasse", "flotteur", "geberit"]):
                        matched = True
                elif any(w in t_lower for w in ["mitigeur", "robinet"]):
                    if any(w in lower for w in ["mitigeur", "robinet", "grohe", "mélangeur"]):
                        matched = True
                elif any(w in t_lower for w in ["tableau électrique", "disjoncteur", "différentiel"]):
                    if any(w in lower for w in ["tableau", "disjoncteur", "différentiel", "schneider", "legrand"]):
                        matched = True
                elif "fuite" in t_lower:
                    if any(w in lower for w in ["fuite", "infrarouge", "caméra"]):
                        matched = True
                elif "débouchage" in t_lower:
                    if any(w in lower for w in ["débouchage", "debouchage", "furet", "engorgement"]):
                        matched = True
                else:
                    # Match par mot-clé distinctif (hors stop-words)
                    keywords = [w for w in t_lower.split() if len(w) >= 4 and w not in CEOAgent.STOP_WORDS]
                    if keywords and any(kw in lower for kw in keywords):
                        matched = True

                if matched:
                    unit_p = float(item.get("unit_price_ht") or item.get("price_ht") or 120.0)
                    cost_p = float(item.get("cost_ht") or (unit_p * 0.55))
                    vat = float(item.get("vat_rate") or 10.0)

                    # PRIORITÉ 1 : Détection d'un prix oral spécifique pour cet équipement
                    oral_price_match = re.search(
                        rf"(?:{re.escape(t_lower[:5])}[a-zÀ-ÿ0-9\s]*)\s*(?:à|pour|de|compte)?\s*([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€|euros?)",
                        lower
                    )
                    if oral_price_match:
                        unit_p = float(oral_price_match.group(1).replace(",", "."))

                    detected_items.append({
                        "reference": item.get("reference", "MAT-01"),
                        "title": item.get("title", ""),
                        "description": item.get("description", ""),
                        "unit": item.get("unit", "u"),
                        "quantity": qty,
                        "unit_price_ht": unit_p,
                        "cost_ht": cost_p,
                        "vat_rate": vat,
                        "line_total_ht": round(qty * unit_p, 2)
                    })

        # 6. Dédoublonnage
        unique_items = []
        seen = set()
        for it in detected_items:
            if it["title"] not in seen:
                seen.add(it["title"])
                unique_items.append(it)

        # Fallback si rien
        if not unique_items:
            unique_items.append({
                "reference": "PREST-FORFAIT",
                "title": "Travaux et réparations sur site",
                "description": clean_text,
                "unit": "forfait",
                "quantity": 1.0,
                "unit_price_ht": 350.0,
                "cost_ht": 140.0,
                "vat_rate": 10.0,
                "line_total_ht": 350.0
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
            "client_phone": client_phone,
            "address": address or "Sur site",
            "items": unique_items,
            "total_ht": round(total_ht, 2),
            "total_tva": round(total_tva, 2),
            "total_ttc": round(total_ttc, 2),
            "estimated_cost_ht": round(total_cost, 2),
            "estimated_margin_euro": round(margin_euro, 2),
            "estimated_margin_rate": margin_rate,
            "summary": f"{len(unique_items)} prestation(s) chiffrée(s) pour {client_name} - {total_ttc:.2f} € TTC"
        }
'''

with open(ceo_agent_path, "w", encoding="utf-8") as f:
    f.write(code)

print("ceo_agent.py réoptimisé avec succès !")
