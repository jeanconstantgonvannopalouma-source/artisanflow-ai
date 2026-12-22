import io
import re
import os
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

GEMINI_VISION_PROMPT = """Tu es un expert en métré BTP et chiffrage d'artisans.
Analyse fidèlement cette image ou ce devis scanné.
Transcris tout le texte, les désignations de travaux/fournitures, les quantités, les prix unitaires HT, les taux de TVA et le nom du client s'il est mentionné.
Sois précis et exhaustif."""

def query_gemini_vision(image_bytes: bytes, mime_type: str = "image/jpeg") -> str:
    """Appel direct REST HTTPS vers Gemini 3.5 Flash pour l'OCR / Vision."""
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return ""

    img_b64 = base64.b64encode(image_bytes).decode("utf-8")
    
    # Modèles par ordre de priorité
    models = ["gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash", "gemini-1.5-flash"]
    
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
                "maxOutputTokens": 2048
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
                        return parts[0]["text"].strip()
        except Exception as e:
            logger.warning(f"Erreur Gemini Vision ({model_name}): {e}")
            
    return ""

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extrait le texte brut ou active l'OCR Vision si c'est un PDF scanné."""
    extracted_text = []

    # 1. Tentative pdfplumber pour texte vectoriel & tableaux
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

    # 2. Repli pypdf
    if not extracted_text and HAS_PYPDF:
        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
            for page in reader.pages:
                t = page.extract_text() or ""
                if t.strip():
                    extracted_text.append(t.strip())
                # Si page scannée (image dans le PDF)
                elif len(page.images) > 0:
                    for img in page.images:
                        ocr_res = query_gemini_vision(img.data, mime_type="image/jpeg")
                        if ocr_res:
                            extracted_text.append(ocr_res)
        except Exception as e:
            logger.warning(f"pypdf warning: {e}")

    return "\n".join(extracted_text).strip()

def extract_text_from_image(image_bytes: bytes, filename: str = "") -> str:
    """Extrait le texte d'une photo de devis ou carnet de chantier via Gemini Vision REST."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
        buffered = io.BytesIO()
        image.convert("RGB").save(buffered, format="JPEG", quality=90)
        jpeg_bytes = buffered.getvalue()
    except Exception as e:
        logger.error(f"Fichier image invalide: {e}")
        return ""

    # 1. Appel Gemini Vision REST (Gemini 3.5 Flash)
    text_out = query_gemini_vision(jpeg_bytes, mime_type="image/jpeg")
    if text_out:
        return text_out

    # 2. Repli OpenAI Vision si clé configurée
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            img_b64 = base64.b64encode(jpeg_bytes).decode("utf-8")
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": GEMINI_VISION_PROMPT},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
                        ]
                    }
                ],
                max_tokens=1500
            )
            return (resp.choices[0].message.content or "").strip()
        except Exception as e:
            logger.warning(f"OpenAI Vision warning: {e}")

    return ""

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
