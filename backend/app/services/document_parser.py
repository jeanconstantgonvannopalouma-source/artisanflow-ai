import io
import re
import os
import json
import base64
import logging
import requests
from typing import Dict, Any, List, Optional
from PIL import Image

try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

logger = logging.getLogger(__name__)

GEMINI_VISION_PROMPT = """Tu es un métreur-chiffreur expert du bâtiment et des travaux publics (BTP) français.
Analyse méticuleusement cette image (devis, facture, bon de commande, carnet manuscrit ou note de chantier).

Extrais fidèlement :
1. Les informations client : Nom complet du client (ex: M. Jean DUPONT), adresse du chantier, numéro de téléphone, email.
2. Les lignes d'ouvrages / prestations / fournitures :
   - Désignation claire des travaux ou matériels
   - Quantité (nombre décimal)
   - Unité (u, h, m2, ml, forfait, ens, etc.)
   - Prix unitaire HT (si mentionné, sinon 0)
   - Taux de TVA applicable (20.0, 10.0 ou 5.5 selon le type de travaux)
   - Montant total HT

Réponds EXCLUSIVEMENT sous forme d'un objet JSON strict valide sans texte avant ni après, avec la structure suivante :
{
  "client_name": "Nom du client",
  "client_address": "Adresse complète du chantier",
  "client_phone": "Numéro si présent",
  "project_title": "Titre synthétique du projet",
  "items": [
    {
      "reference": "REF01",
      "title": "Désignation précise de la prestation ou fourniture",
      "description": "Détails techniques complémentaires",
      "quantity": 1.0,
      "unit": "u",
      "unit_price_ht": 0.0,
      "vat_rate": 10.0,
      "total_ht": 0.0
    }
  ],
  "raw_transcription": "Transcription intégrale de tout le texte lisible sur le document"
}
"""

def query_gemini_vision(image_bytes: bytes, mime_type: str = "image/jpeg") -> Dict[str, Any]:
    """Appel direct REST vers les modèles Gemini Flash & Pro récents pour l'OCR et l'analyse visuelle BTP."""
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return {}

    img_b64 = base64.b64encode(image_bytes).decode("utf-8")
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
                        {"text": GEMINI_VISION_PROMPT},
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": img_b64
                            }
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 3000
            }
        }

        try:
            resp = requests.post(url, json=payload, timeout=45)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        raw_ans = parts[0]["text"].strip()
                        # Nettoyer d'éventuels backticks markdown
                        if "```json" in raw_ans:
                            raw_ans = raw_ans.split("```json")[1].split("```")[0].strip()
                        elif "```" in raw_ans:
                            raw_ans = raw_ans.split("```")[1].split("```")[0].strip()
                        try:
                            parsed_json = json.loads(raw_ans)
                            return parsed_json
                        except Exception:
                            return {"raw_transcription": raw_ans}
        except Exception as e:
            logger.warning(f"Erreur Gemini Vision ({model_name}): {e}")

    return {}

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extrait le texte brut ou active l'OCR Vision si c'est un PDF scanné."""
    extracted_text = []
    if HAS_PDFPLUMBER:
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    text = page.extract_text(layout=True) or ""
                    if text.strip():
                        extracted_text.append(text.strip())
                    tables = page.extract_tables() or []
                    for table in tables:
                        for row in table:
                            if row:
                                row_clean = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                                if row_clean:
                                    extracted_text.append(" | ".join(row_clean))
        except Exception as e:
            logger.warning(f"pdfplumber warning: {e}")

    if not extracted_text and HAS_PYPDF:
        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
            for page in reader.pages:
                t = page.extract_text() or ""
                if t.strip():
                    extracted_text.append(t.strip())
        except Exception as e:
            logger.warning(f"pypdf warning: {e}")

    return "\n".join(extracted_text).strip()

def extract_text_from_image(image_bytes: bytes, filename: str = "") -> Dict[str, Any]:
    """Extrait et structure les données d'une image BTP via Gemini Vision."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
        buffered = io.BytesIO()
        image.convert("RGB").save(buffered, format="JPEG", quality=90)
        jpeg_bytes = buffered.getvalue()
    except Exception as e:
        logger.error(f"Fichier image invalide: {e}")
        return {}

    vision_data = query_gemini_vision(jpeg_bytes, mime_type="image/jpeg")
    return vision_data

def parse_structured_quote_lines(raw_text: str, default_hourly_rate: float = 65.0) -> List[Dict[str, Any]]:
    """Parse les lignes textuelles pour en extraire les ouvrages."""
    lines = raw_text.splitlines()
    detected_items = []
    line_pattern = re.compile(
        r"^(.+?)\s+([0-9]+(?:[\.,][0-9]+)?)\s*(u|h|m2|m²|ml|kg|l|forfait|ens)?\s+([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€)?\s*(?:([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€)?)?$",
        re.IGNORECASE
    )
    for line in lines:
        line_str = line.strip()
        if not line_str or len(line_str) < 4:
            continue
        if re.search(r"total\s+(?:ht|ttc|tva)|net\s+à\s+payer|acompte|siret|iban", line_str, re.IGNORECASE):
            continue
        match = line_pattern.match(line_str)
        if match:
            title = match.group(1).strip().lstrip("-*• ")
            qty = float(match.group(2).replace(",", "."))
            unit = match.group(3) or "u"
            pu = float(match.group(4).replace(",", "."))
            total_ht = float(match.group(5).replace(",", ".")) if match.group(5) else round(qty * pu, 2)
            if pu > 0:
                detected_items.append({
                    "reference": f"DOC-{len(detected_items)+1:02d}",
                    "title": title,
                    "description": "",
                    "unit": unit.lower(),
                    "quantity": qty,
                    "unit_price_ht": pu,
                    "cost_ht": round(pu * 0.40, 2),
                    "vat_rate": 10.0,
                    "line_total_ht": total_ht
                })
    return detected_items
