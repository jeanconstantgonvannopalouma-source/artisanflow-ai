import os
import re
import json
import logging
import requests
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

GEMINI_TEXT_PROMPT = """Tu es un métreur-chiffreur expert BTP pour artisans français (plomberie, électricité, maçonnerie, peinture, menuiserie, rénovation).
Analyse les notes de chantier ou la dictée vocale suivante de l'artisan.

Données contextuelles disponibles dans le catalogue de l'artisan :
{catalog_context}

Taux horaire de l'artisan : {hourly_rate} € HT/h.
Taux de TVA par défaut : {default_vat}%.

Consignes strictes :
1. Si le texte ne contient AUCUNE description de travaux, métré ou prestation BTP (ex: simple salutation comme "salut", "bonjour", "test"), réponds STRICTEMENT avec : {"error": "Aucun ouvrage ou prestation BTP détecté. Veuillez décrire vos travaux (ex: Remplacement chauffe-eau 200L et pose mitigeur)."}
2. Si des travaux sont décrits, extrais :
   - client_name (Nom du client si mentionné, sinon "Client Particulier")
   - client_address (Adresse du chantier si mentionnée, sinon "Sur site")
   - client_phone (Numéro si mentionné)
   - items : tableau d'ouvrages avec :
     * reference (code court ou REF-xx)
     * title (désignation professionnelle et claire)
     * description (détails techniques)
     * quantity (nombre décimal)
     * unit (u, h, m2, ml, forfait, ens)
     * unit_price_ht (prix unitaire HT de vente)
     * cost_ht (coût d'achat estimé des fournitures/matériaux HT, 0 si main d'œuvre pure)
     * vat_rate (5.5 pour rénovation énergétique, 10.0 pour amélioration/rénovation logement > 2 ans, 20.0 pour neuf)

Réponds EXCLUSIVEMENT sous forme d'un objet JSON strict valide sans backticks ni texte additionnel :
{
  "client_name": "Nom",
  "client_address": "Adresse",
  "client_phone": "",
  "items": [
    {
      "reference": "REF01",
      "title": "Titre prestation",
      "description": "Détails",
      "quantity": 1.0,
      "unit": "u",
      "unit_price_ht": 150.0,
      "cost_ht": 60.0,
      "vat_rate": 10.0
    }
  ]
}
"""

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
        cat_str = chr(10).join(catalog_summary) if catalog_summary else "Catalogue standard BTP."

        prompt = GEMINI_TEXT_PROMPT.format(
            catalog_context=cat_str,
            hourly_rate=hourly_rate,
            default_vat=default_vat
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
                            {"text": f"Notes de chantier à chiffrer : \n{text_input}"}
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

        # Rejet immédiat des salutations sans contenu BTP
        greetings = ["salut", "bonjour", "hello", "hi", "test", "coucou", "yo", "bonsoir", "test1", "azerty"]
        if lower in greetings or len(clean_text) < 4:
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

        # 2. Moteur déterministe local si Gemini non disponible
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
        for item in catalog_items:
            t_lower = item.get("title", "").lower()
            if any(k in lower for k in t_lower.split() if len(k) > 4):
                unit_p = float(item.get("unit_price_ht") or item.get("price_ht") or 0.0)
                cost_p = float(item.get("cost_ht") or 0.0)
                vat = float(item.get("vat_rate") or default_vat)
                detected_items.append({
                    "reference": item.get("reference", "ART-01"),
                    "title": item.get("title", "Prestation BTP"),
                    "description": item.get("description", ""),
                    "unit": item.get("unit", "u"),
                    "quantity": 1.0,
                    "unit_price_ht": unit_p,
                    "cost_ht": cost_p,
                    "vat_rate": vat,
                    "line_total_ht": round(unit_p, 2)
                })

        if not detected_items:
            return {"error": "Aucun ouvrage ou prestation BTP détecté. Veuillez décrire vos travaux (ex : Remplacement chauffe-eau 200L et pose mitigeur)."}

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
