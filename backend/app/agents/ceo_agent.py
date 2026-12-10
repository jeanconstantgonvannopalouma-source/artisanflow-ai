import re
import unicodedata
from typing import List, Dict, Any, Optional

def normalize_text(text: str) -> str:
    """Supprime les accents, met en minuscule et standardise les tirets."""
    if not text:
        return ""
    nfkd = unicodedata.normalize('NFKD', text)
    ascii_text = nfkd.encode('ASCII', 'ignore').decode('utf-8').lower()
    return re.sub(r"[\s\-_']+", " ", ascii_text).strip()

class CEOAgent:
    """
    Agent BTP avec Bouclier Anti-Hallucination Strict :
    - Zéro invention : ne crée que ce qui est explicitement mentionné.
    - Matching intelligent du catalogue avec normalisation d'accents.
    - Rejet immédiat si aucune prestation exploitable.
    """

    BTP_KEYWORDS = {
        "remplacement", "remplacer", "pose", "poser", "installation", "installer",
        "chauffe eau", "chauffeeau", "chauffe", "ballon", "cumulus", "fuite", "joint", "robinet",
        "mitigeur", "radiateur", "chaudiere", "pompe", "evier", "wc", "tuyau",
        "cuivre", "per", "multicouche", "devis", "heure", "heures", "mo", "main",
        "carrelage", "baignoire", "douche", "bac", "sani", "sanibroyeur", "placo",
        "peinture", "electricite", "tableau", "disjoncteur", "gaine", "evacuation",
        "securite", "siphon", "chasse", "flotteur", "debouchage", "entretien"
    }

    # Termes métier spécifiques pour matching direct du catalogue
    MATERIAL_CONCEPTS = [
        {"terms": ["chauffe eau", "chauffeeau", "ballon", "cumulus"], "ref_prefix": "CH-ATL"},
        {"terms": ["groupe securite", "groupe de securite", "securite"], "ref_prefix": "CH-GRP"},
        {"terms": ["mitigeur", "robinet", "robinetterie"], "ref_prefix": "SAN-ROB"},
        {"terms": ["chasse d eau", "chasse eau", "flotteur", "geberit"], "ref_prefix": "SAN-MEC"},
        {"terms": ["chaudiere gaz", "chaudiere condensation", "entretien chaudiere"], "ref_prefix": "CH-ENT"},
        {"terms": ["camera thermique", "recherche fuite"], "ref_prefix": "DEP-DIAG"},
        {"terms": ["debouchage", "furet", "haute pression"], "ref_prefix": "DEP-DEB"},
    ]

    def analyze_field_notes(
        self,
        text_input: str,
        catalog_items: Optional[List[Dict[str, Any]]] = None,
        company_settings: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        if not text_input or len(text_input.strip().split()) < 3:
            return {
                "error": "Aucune parole ou consigne exploitable détectée. Veuillez préciser les travaux à chiffrer.",
                "items": [],
                "client_name": None
            }

        clean_text = text_input.strip()
        norm_text = normalize_text(clean_text)
        settings = company_settings or {}
        artisan_hourly_rate = float(settings.get("hourly_rate_ht") or 65.0)

        # 1. Vérification Anti-Bruit
        has_context = any(kw in norm_text for kw in self.BTP_KEYWORDS)
        if not has_context:
            return {
                "error": "Le texte détecté ne contient aucune mention de travaux ou matériel BTP.",
                "transcribed_text": clean_text,
                "items": []
            }

        # 2. Extraction du Client
        client_name = "Client Particulier"
        client_match = re.search(
            r"(?:chez|client|madame|monsieur|m\.|mme|pour)\s+([A-ZÀ-ÿa-z]+(?:\s+[A-ZÀ-ÿa-z]+)?)",
            clean_text,
            re.IGNORECASE
        )
        if client_match:
            cand = client_match.group(1).strip()
            norm_cand = normalize_text(cand)
            if not any(w in norm_cand for w in ["remplac", "faire", "tout", "chauffe", "pose", "fuite", "trois", "deux"]):
                client_name = cand.title()

        # 3. Extraction Téléphone & Adresse
        client_phone = ""
        phone_match = re.search(r"(?:0|\+33\s?)[1-9](?:[\s.-]?[0-9]{2}){4}", clean_text)
        if phone_match:
            client_phone = phone_match.group(0).strip()

        address = ""
        address_match = re.search(
            r"(?:au|à|rue|avenue|boulevard|allée|impasse|chemin)\s+([0-9]{1,4}\s+(?:rue|avenue|bd|boulevard|allée|impasse|chemin)?\s*[A-ZÀ-ÿa-z'\-]+(?:\s+[A-ZÀ-ÿa-z'\-]+)*(?:\s+[0-9]{5})?(?:\s+[A-ZÀ-ÿa-z]+)?)",
            clean_text,
            re.IGNORECASE
        )
        if address_match:
            address = address_match.group(0).strip()

        detected_items = []

        # 4. Détection stricte de la Main d'Œuvre
        h_match = re.search(r"([0-9]+(?:[\.,][0-9]+)?)\s*(?:h|heures?|heure)\s*(?:de\s+main(?:\s+d['’]oe?uvre)?)?", norm_text)
        has_mo_keyword = any(w in norm_text for w in ["main d oeuvre", "temps de pose", "mo a", "heures de pose"])
        if h_match or has_mo_keyword:
            hours = float(h_match.group(1).replace(",", ".")) if h_match else 2.0
            oral_mo_match = re.search(r"(?:main\s*d\s*oeuvre|mo|pose)\s*(?:a|pour|de)?\s*([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€|euros?)", norm_text)
            unit_price = float(oral_mo_match.group(1).replace(",", ".")) if oral_mo_match else artisan_hourly_rate
            cost_ht = round(unit_price * 0.35, 2)
            detected_items.append({
                "reference": "MO-QUALIF",
                "title": "Main d'œuvre qualifiée & Pose",
                "description": f"Intervention de {hours:g} heure(s) au tarif horaire de {unit_price:.2f} € HT",
                "unit": "h",
                "quantity": hours,
                "unit_price_ht": unit_price,
                "cost_ht": cost_ht,
                "vat_rate": 10.0,
                "line_total_ht": round(hours * unit_price, 2)
            })

        # 5. Mappage intelligent du Catalogue
        if catalog_items:
            for item in catalog_items:
                ref = item.get("reference", "")
                title_norm = normalize_text(item.get("title", ""))

                # Ignorer la ligne générique de MO du catalogue si on a déjà extrait la MO
                if "main d oeuvre" in title_norm and any(it["reference"] == "MO-QUALIF" for it in detected_items):
                    continue

                matched = False
                # Vérification via les concepts métiers
                for concept in self.MATERIAL_CONCEPTS:
                    if any(term in norm_text for term in concept["terms"]):
                        if ref.startswith(concept["ref_prefix"]) or any(t in title_norm for t in concept["terms"]):
                            matched = True
                            break

                # Correspondance textuelle directe
                if not matched:
                    words = [w for w in title_norm.split() if len(w) >= 4 and w not in ["remplacement", "forfait", "pose", "installation"]]
                    if words and all(w in norm_text for w in words):
                        matched = True

                if matched:
                    # Éviter les doublons
                    if not any(it["reference"] == ref for it in detected_items):
                        pu = float(item.get("unit_price_ht", 0.0) or item.get("price_ht", 0.0))
                        cost = float(item.get("cost_ht", 0.0))
                        vat = float(item.get("vat_rate", 10.0))
                        detected_items.append({
                            "reference": ref or "ART",
                            "title": item["title"],
                            "description": item.get("description", ""),
                            "unit": item.get("unit", "u"),
                            "quantity": 1.0,
                            "unit_price_ht": pu,
                            "cost_ht": cost,
                            "vat_rate": vat,
                            "line_total_ht": pu
                        })

        # 6. Garde-fou ultime
        if not detected_items:
            return {
                "error": "Aucune fourniture ni main d'œuvre concrète n'a été comprise. Veuillez mentionner le matériel ou le temps de pose.",
                "transcribed_text": clean_text,
                "items": [],
                "client_name": client_name
            }

        return {
            "client_name": client_name,
            "client_phone": client_phone,
            "address": address,
            "items": detected_items,
            "transcribed_text": clean_text
        }
