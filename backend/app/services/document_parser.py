import io
import re
import os
import logging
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

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extrait le texte brut et les tableaux d'un PDF de devis/facture."""
    extracted_text = []

    # 1. Tentative avec pdfplumber si disponible
    if HAS_PDFPLUMBER:
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    text = page.extract_text(layout=True) or ""
                    if text.strip():
                        extracted_text.append(text.strip())
                    tables = page.extract_tables()
                    for table in tables:
                        for row in table:
                            row_clean = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                            if row_clean:
                                extracted_text.append(" | ".join(row_clean))
        except Exception as e:
            logger.warning(f"pdfplumber erreur: {e}")

    # 2. Repli avec pypdf
    if not extracted_text and HAS_PYPDF:
        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
            for page in reader.pages:
                t = page.extract_text() or ""
                if t.strip():
                    extracted_text.append(t.strip())
        except Exception as e:
            logger.error(f"pypdf erreur: {e}")

    return "\n".join(extracted_text)

def extract_text_from_image(image_bytes: bytes, filename: str = "") -> str:
    """Extrait le texte d'une photo de devis ou de carnet de chantier."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
    except Exception as e:
        logger.error(f"Fichier image invalide: {e}")
        return ""

    # Tentative Gemini Vision
    gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if gemini_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=gemini_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content([
                "Tu es un expert en métré BTP. Transcris fidèlement tout le texte, les montants, quantités, prix et coordonnées client présents sur cette photo de devis ou carnet de chantier.",
                image
            ])
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            logger.warning(f"Échec Gemini Vision: {e}")

    # Tentative OpenAI Vision
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        try:
            import base64
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            buffered = io.BytesIO()
            image.convert("RGB").save(buffered, format="JPEG")
            img_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
            
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Transcris tout le texte, les lignes de fournitures/pose et les montants de cette photo de devis BTP."},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
                        ]
                    }
                ],
                max_tokens=1000
            )
            text_out = resp.choices[0].message.content or ""
            if text_out.strip():
                return text_out.strip()
        except Exception as e:
            logger.warning(f"Échec OpenAI Vision: {e}")

    # Tentative Pytesseract
    try:
        import pytesseract
        ocr_text = pytesseract.image_to_string(image, lang="fra")
        if ocr_text and len(ocr_text.strip()) > 10:
            return ocr_text.strip()
    except Exception:
        pass

    return "Photo de chantier reçue. Veuillez vérifier et compléter les informations détectées."

def parse_structured_quote_lines(raw_text: str, default_hourly_rate: float = 65.0) -> List[Dict[str, Any]]:
    lines = raw_text.splitlines()
    detected_items = []

    line_pattern = re.compile(
        r"^(.+?)\s+([0-9]+(?:[\.,][0-9]+)?)\s*(u|h|m2|m²|ml|kg|l|forfait|ens)?\s+([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€)?\s*(?:([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€)?)?$",
        re.IGNORECASE
    )

    for line in lines:
        line_str = line.strip()
        if not line_str or len(line_str) < 5:
            continue
            
        if re.search(r"total\s+(?:ht|ttc|tva)|net\s+à\s+payer|acompte|siret|iban", line_str, re.IGNORECASE):
            continue

        match = line_pattern.match(line_str)
        if match:
            title = match.group(1).strip()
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