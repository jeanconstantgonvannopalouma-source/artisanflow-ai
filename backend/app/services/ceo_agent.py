import re
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

class CEOAgent:
    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def _get_artisan_rate(self, tenant_id: str) -> float:
        rate = 65.0
        if self.db and tenant_id:
            try:
                row = self.db.execute(text("SELECT hourly_rate_ht FROM company_settings WHERE tenant_id = :t LIMIT 1"), {"t": tenant_id}).mappings().first()
                if row and row.get("hourly_rate_ht"):
                    rate = float(row["hourly_rate_ht"])
            except Exception:
                pass
        return rate

    def process_raw_text(self, text_input: str, tenant_id: str = "1f6bab05-2753-49da-a452-1c4ee6ea9a88") -> Dict[str, Any]:
        hourly_rate = self._get_artisan_rate(tenant_id)
        raw = text_input.strip()
        lower = raw.lower()

        client_name = "Client Particulier"
        m_client = re.search(r'(?:chez|pour|client\s*:?|de\s+m\.|de\s+mme)\s+([A-ZÀ-ÿ][a-zà-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zà-ÿ]+)?)', raw, re.IGNORECASE)
        if m_client:
            client_name = m_client.group(1).strip()

        dictated_prices = [float(p.replace(',', '.')) for p in re.findall(r'(\d+(?:[.,]\d{1,2})?)\s*(?:€|euros|euro)', lower)]

        m_hours = re.search(r'(\d+(?:[.,]\d{1,2})?)\s*(?:h|heure|heures)', lower)
        hours_qty = float(m_hours.group(1).replace(',', '.')) if m_hours else None

        extracted_items = []

        if any(w in lower for w in ["chauf", "ballon", "cumulus", "chauffe-eau"]):
            price = dictated_prices[0] if dictated_prices else 650.0
            extracted_items.append({
                "reference": "CH-200L",
                "title": "Chauffe-eau 200L Stéatite Atlantic",
                "description": "Fourniture du chauffe-eau",
                "quantity": 1.0,
                "unit": "u",
                "unit_price_ht": price,
                "cost_ht": round(price * 0.6, 2),
                "vat_rate": 10.0,
                "total_ht": price
            })

        if any(w in lower for w in ["groupe", "sécurité", "securite"]):
            extracted_items.append({
                "reference": "GS-3/4",
                "title": "Groupe de sécurité droit 3/4 NF",
                "description": "Fourniture groupe et siphon",
                "quantity": 1.0,
                "unit": "u",
                "unit_price_ht": 45.0,
                "cost_ht": 18.0,
                "vat_rate": 10.0,
                "total_ht": 45.0
            })

        if hours_qty or "main d'oeuvre" in lower or "pose" in lower or "remplacement" in lower:
            qty = hours_qty if hours_qty else 2.5
            total_mo = round(qty * hourly_rate, 2)
            extracted_items.append({
                "reference": "MO-PRO",
                "title": f"Main d\'œuvre qualifiée ({qty:g}h)",
                "description": "Pose et raccordements",
                "quantity": float(qty),
                "unit": "h",
                "unit_price_ht": hourly_rate,
                "cost_ht": round(hourly_rate * 0.35, 2),
                "vat_rate": 10.0,
                "total_ht": total_mo
            })

        if not extracted_items:
            price = dictated_prices[0] if dictated_prices else hourly_rate * 2
            extracted_items.append({
                "reference": "PREST-DIVERS",
                "title": "Prestation de plomberie",
                "description": raw[:120],
                "quantity": 1.0,
                "unit": "forfait",
                "unit_price_ht": price,
                "cost_ht": round(price * 0.4, 2),
                "vat_rate": 10.0,
                "total_ht": price
            })

        total_ht = sum(i["total_ht"] for i in extracted_items)
        total_tva = sum(round(i["total_ht"] * (i["vat_rate"] / 100.0), 2) for i in extracted_items)
        total_ttc = round(total_ht + total_tva, 2)
        total_cost = sum(i.get("cost_ht", 0.0) * i["quantity"] for i in extracted_items)
        gross_margin = round(((total_ht - total_cost) / total_ht * 100), 1) if total_ht > 0 else 35.0

        return {
            "client_name": client_name,
            "client_address": "",
            "items": extracted_items,
            "extracted_items": extracted_items,
            "total_ht": round(total_ht, 2),
            "total_tva": round(total_tva, 2),
            "total_ttc": total_ttc,
            "gross_margin_pct": gross_margin,
            "hourly_rate_used": hourly_rate
        }
