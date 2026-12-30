import os
import re
import json
import logging
import requests
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class CEOAgent:
    """Agent orchestrateur intelligent BTP avec moteur Gemini & repli déterministe."""

    def _query_gemini(self, text_input: str, catalog_items: List[Dict[str, Any]], company_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            return None

        hourly_rate = float(company_info.get("hourly_rate_ht") or 65.0)
        default_vat = float(company_info.get("default_vat_rate") or 10.0)

        catalog_summary = []
        if catalog_items:
            for it in catalog_items[:30]:
                catalog_summary.append(f"- {it.get('title')}: Prix Vente HT {it.get('unit_price_ht', 0)}€, Coût Achat HT {it.get('cost_ht', 0)}€, TVA {it.get('vat_rate', 10)}%")
        cat_str = "\n".join(catalog_summary) if catalog_summary else "Catalogue standard BTP."

        prompt = (
            "Tu es un métreur-chiffreur expert BTP pour artisans français (plomberie, électricité, maçonnerie, peinture, menuiserie, rénovation).\n"
            "Analyse les notes de chantier ou la dictée vocale suivante de l'artisan.\n\n"
            f"Catalogue de l'artisan :\n{cat_str}\n\n"
            f"Taux horaire : {hourly_rate} € HT/h. TVA par défaut : {default_vat}%.\n\n"
            "Consignes strictes :\n"
            "1. Si le texte ne contient AUCUNE description de travaux (ex: simple salutation comme 'salut', 'bonjour'), réponds : {\"error\": \"Aucun ouvrage ou prestation BTP détecté.\"}\n"
            "2. Si des travaux sont décrits (même s'il y a un 'salut' ou 'bonjour' au début), extrais :\n"
            "   - client_name (Nom du client si mentionné, sinon 'Client Particulier')\n"
            "   - client_address (Adresse du chantier si mentionnée, sinon 'Sur site')\n"
            "   - items : tableau d'ouvrages avec : reference, title, description, quantity (float), unit (u, h, m2, forfait), unit_price_ht (float), cost_ht (float), vat_rate (float).\n\n"
            "Réponds UNIQUEMENT sous forme d'un objet JSON strict valide sans texte avant ni après :\n"
            "{\n"
            "  \"client_name\": \"M. Dupont\",\n"
            "  \"client_address\": \"Sur site\",\n"
            "  \"items\": [\n"
            "    {\n"
            "      \"reference\": \"PLOMB-01\",\n"
            "      \"title\": \"Remplacement chauffe-eau 200L\",\n"
            "      \"description\": \"Fourniture et pose\",\n"
            "      \"quantity\": 1.0,\n"
            "      \"unit\": \"u\",\n"
            "      \"unit_price_ht\": 850.0,\n"
            "      \"cost_ht\": 450.0,\n"
            "      \"vat_rate\": 10.0\n"
            "    }\n"
            "  ]\n"
            "}"
        )

        models = [
            "gemini-flash-latest",
            "gemini-2.5-pro",
            "gemini-pro-latest",
            "gemini-flash-lite-latest",
            "gemini-2.5-flash"
        ]

        for model_name in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": prompt},
                            {"text": f"Notes de chantier de l'artisan :\n{text_input}"}
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.1,
                    "maxOutputTokens": 2048
                }
            }
            try:
                resp = requests.post(url, json=payload, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts and "text" in parts[0]:
                            raw_ans = parts[0]["text"].strip()
                            if "```json" in raw_ans:
                                raw_ans = raw_ans.split("```json")[1].split("```")[0].strip()
                            elif "```" in raw_ans:
                                raw_ans = raw_ans.split("```")[1].split("```")[0].strip()
                            try:
                                return json.loads(raw_ans)
                            except Exception:
                                pass
            except Exception as e:
                logger.warning(f"Gemini API warning ({model_name}): {e}")

        return None

    def analyze_field_notes(
        self,
        text_input: str,
        catalog_items: Optional[List[Dict[str, Any]]] = None,
        company_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        if not text_input or len(text_input.strip()) < 3:
            return {"error": "Texte trop court pour être analysé"}

        clean_text = text_input.strip()
        lower = clean_text.lower()
        company_info = company_info or {}
        catalog_items = catalog_items or []
        default_vat = float(company_info.get("default_vat_rate", 10.0))
        hourly_rate = float(company_info.get("hourly_rate_ht", 65.0))

        # Rejet strict SEULEMENT si la saisie est UNIQUEMENT une salutation sans travaux
        pure_greetings = ["salut", "bonjour", "hello", "hi", "test", "coucou", "yo", "bonsoir", "salut.", "bonjour!"]
        if lower in pure_greetings:
            return {"error": "Aucun ouvrage ou prestation BTP détecté. Veuillez décrire vos travaux (ex : Remplacement chauffe-eau 200L et pose mitigeur chez M. Dupont)."}

        # 1. Tentative d'analyse via Gemini
        gemini_result = self._query_gemini(clean_text, catalog_items, company_info)
        if gemini_result and isinstance(gemini_result, dict):
            if "error" in gemini_result:
                return gemini_result
            if gemini_result.get("items"):
                items = gemini_result["items"]
                for it in items:
                    it["unit_price_ht"] = float(it.get("unit_price_ht") or 0.0)
                    it["quantity"] = float(it.get("quantity") or 1.0)
                    it["cost_ht"] = float(it.get("cost_ht") or 0.0)
                    it["vat_rate"] = float(it.get("vat_rate") or default_vat)
                    it["line_total_ht"] = round(it["quantity"] * it["unit_price_ht"], 2)

                tot_ht = sum(it["line_total_ht"] for it in items)
                tot_tva = sum(it["line_total_ht"] * (it["vat_rate"] / 100.0) for it in items)
                tot_ttc = tot_ht + tot_tva
                tot_cost = sum(it["quantity"] * it["cost_ht"] for it in items)
                margin_euro = tot_ht - tot_cost
                margin_pct = round((margin_euro / tot_ht) * 100, 1) if tot_ht > 0 else 0.0

                return {
                    "status": "success",
                    "client_name": gemini_result.get("client_name") or "Client Particulier",
                    "address": gemini_result.get("client_address") or "Sur site",
                    "items": items,
                    "total_ht": round(tot_ht, 2),
                    "total_tva": round(tot_tva, 2),
                    "total_ttc": round(tot_ttc, 2),
                    "estimated_cost_ht": round(tot_cost, 2),
                    "estimated_margin_euro": round(margin_euro, 2),
                    "estimated_margin_rate": margin_pct,
                    "summary": f"{len(items)} prestation(s) - {tot_ttc:.2f} € TTC"
                }

        # 2. Moteur déterministe local de secours si Gemini non configuré
        client_name = "Client Particulier"
        client_match = re.search(
            r"(?:chez|client|madame|monsieur|m\.|mme|pour|de)\s+([A-ZÀ-ÿa-z]+(?:\s+[A-ZÀ-ÿa-z]+)?)",
            clean_text,
            re.IGNORECASE
        )
        if client_match:
            cand = client_match.group(1).strip()
            if not any(w in cand.lower() for w in ["remplac", "faire", "tout", "tous", "chauffe", "chauf", "au", "le", "la"]):
                client_name = cand.title()

        detected_items = []
        # Recherche par mots clés BTP
        if any(w in lower for w in ["chauffe-eau", "ballon", "cumulus"]):
            detected_items.append({
                "reference": "PLOMB-BALLON",
                "title": "Fourniture et pose chauffe-eau électrique 200L",
                "description": "Remplacement standard avec raccordements et groupe de sécurité",
                "unit": "u",
                "quantity": 1.0,
                "unit_price_ht": 890.0,
                "cost_ht": 420.0,
                "vat_rate": 10.0,
                "line_total_ht": 890.0
            })
        if any(w in lower for w in ["mitigeur", "robinet", "lavabo", "évier"]):
            detected_items.append({
                "reference": "PLOMB-MITIG",
                "title": "Fourniture et remplacement mitigeur monocommande",
                "description": "Pose avec flexibles et étanchéité",
                "unit": "u",
                "quantity": 1.0,
                "unit_price_ht": 165.0,
                "cost_ht": 65.0,
                "vat_rate": 10.0,
                "line_total_ht": 165.0
            })

        if not detected_items:
            detected_items.append({
                "reference": "PREST-01",
                "title": "Prestation de rénovation et travaux BTP",
                "description": clean_text[:120],
                "unit": "forfait",
                "quantity": 1.0,
                "unit_price_ht": hourly_rate * 3.0,
                "cost_ht": hourly_rate * 1.0,
                "vat_rate": default_vat,
                "line_total_ht": round(hourly_rate * 3.0, 2)
            })

        tot_ht = sum(it["line_total_ht"] for it in detected_items)
        tot_tva = sum(it["line_total_ht"] * (it["vat_rate"] / 100.0) for it in detected_items)
        tot_ttc = tot_ht + tot_tva
        tot_cost = sum(it["quantity"] * it["cost_ht"] for it in detected_items)
        margin_euro = tot_ht - tot_cost
        margin_pct = round((margin_euro / tot_ht) * 100, 1) if tot_ht > 0 else 0.0

        return {
            "status": "success",
            "client_name": client_name,
            "address": "Sur site",
            "items": detected_items,
            "total_ht": round(tot_ht, 2),
            "total_tva": round(tot_tva, 2),
            "total_ttc": round(tot_ttc, 2),
            "estimated_cost_ht": round(tot_cost, 2),
            "estimated_margin_euro": round(margin_euro, 2),
            "estimated_margin_rate": margin_pct,
            "summary": f"{len(detected_items)} prestation(s) - {tot_ttc:.2f} € TTC"
        }
