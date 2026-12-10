import os

# 1. Mise à jour de ceo_agent.py
ceo_agent_path = os.path.join("app", "agents", "ceo_agent.py")
ceo_agent_code = '''import re
from typing import List, Dict, Any, Optional

class CEOAgent:
    """
    Agent IA BTP - Règle stricte des 3 priorités :
    1. Prix imposé oralement par l'artisan (Priorité Absolue)
    2. Catalogue personnel de l'artisan (catalog_items)
    3. Taux horaire configuré par l'artisan (company_settings)
    """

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
        
        # Taux horaire de cet artisan précis (défaut 65€ si non configuré)
        artisan_hourly_rate = float(settings.get("hourly_rate_ht") or 65.0)
        target_margin_pct = float(settings.get("margin_target_pct") or 35.0)

        # 1. Extraction intelligente du nom de client
        client_name = "Client Particulier"
        client_match = re.search(
            r"(?:chez|client|madame|monsieur|m\.|mme|pour|de)\s+([A-ZÀ-ÿa-z]+(?:\s+[A-ZÀ-ÿa-z]+)?)",
            clean_text,
            re.IGNORECASE
        )
        if client_match:
            cand = client_match.group(1).strip()
            blacklist = ["remplac", "faire", "tout", "tous", "chauffe", "chauf", "au", "le", "la", "devis", "chantier", "pose"]
            if not any(w in cand.lower() for w in blacklist) and len(cand) > 1:
                client_name = cand.title()

        # 2. Extraction du numéro de téléphone
        client_phone = ""
        phone_match = re.search(r"(?:0|\+33\s?)[1-9](?:[\s.-]?[0-9]{2}){4}", clean_text)
        if phone_match:
            client_phone = phone_match.group(0).strip()

        # 3. Extraction de l'adresse de chantier
        address = ""
        address_match = re.search(
            r"(?:au|à|rue|avenue|boulevard|allée|impasse|chemin)\s+([0-9]{1,4}\s+(?:rue|avenue|bd|boulevard|allée|impasse|chemin)?\s*[A-ZÀ-ÿa-z'\-]+(?:\s+[A-ZÀ-ÿa-z'\-]+)*(?:\s+[0-9]{5})?(?:\s+[A-ZÀ-ÿa-z]+)?)",
            clean_text,
            re.IGNORECASE
        )
        if address_match:
            address = address_match.group(0).strip()

        detected_items = []

        # 4. Détection de Main d'Œuvre avec Taux Horaire Personnalisé de l'artisan
        labor_hours = None
        h_match = re.search(r"([0-9]+(?:[\.,][0-9]+)?)\s*(?:h|heures?|heure)\s*(?:de\s+main(?:\s+d['’]oe?uvre)?)?", lower)
        if h_match:
            try:
                labor_hours = float(h_match.group(1).replace(",", "."))
            except Exception:
                labor_hours = 1.0

        if labor_hours is not None or any(w in lower for w in ["main d'oeuvre", "main d'œuvre", "pose", "installation"]):
            hours = labor_hours if labor_hours is not None else 2.0
            
            # Vérifier si l'artisan a imposé un prix oral pour la MO (ex: "mo à 200€")
            oral_mo_price = None
            oral_mo_match = re.search(r"(?:main\s*d['’]oe?uvre|mo|pose)\s*(?:à|pour|de)?\s*([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€|euros?)", lower)
            if oral_mo_match:
                oral_mo_price = float(oral_mo_match.group(1).replace(",", "."))

            unit_price = oral_mo_price if oral_mo_price is not None else artisan_hourly_rate
            cost_ht = round(unit_price * 0.35, 2) # Coût estimé (charges/salaires)
            line_total = round(hours * unit_price, 2)

            detected_items.append({
                "reference": "MO-STD",
                "title": "Main d'œuvre qualifiée & Pose",
                "description": f"Temps d'intervention estimé : {hours} heure(s) au tarif horaire de {unit_price:.2f} € HT/h",
                "unit": "h",
                "quantity": hours,
                "unit_price_ht": unit_price,
                "cost_ht": cost_ht,
                "vat_rate": 10.0,
                "line_total_ht": line_total
            })

        # 5. Recherche dans le Catalogue personnel de l'artisan
        if catalog_items:
            for item in catalog_items:
                t_lower = item.get("title", "").lower()
                matched = False
                qty = 1.0

                # Quantité dictée avant l'article (ex: "2 mitigeurs", "3 disjoncteurs")
                specific_qty_match = re.search(rf"([0-9]+)\s*(?:x\s*)?{re.escape(t_lower[:6])}", lower)
                if specific_qty_match:
                    try:
                        qty = float(specific_qty_match.group(1))
                    except Exception:
                        qty = 1.0

                # Matchs BTP fréquents
                if any(w in t_lower for w in ["chauffe-eau", "ballon"]):
                    if any(w in lower for w in ["chauf eau", "chaufe eau", "chauffe-eau", "chauffe eau", "ballon", "cumulus", "atlantic", "stéatite", "thermodynamique"]):
                        matched = True
                elif "groupe de sécurité" in t_lower:
                    if any(w in lower for w in ["groupe de sécurité", "groupe sécurité", "groupe", "siphon"]):
                        matched = True
                elif any(w in t_lower for w in ["électrique", "tableau", "circuit", "disjoncteur"]):
                    if any(w in lower for w in ["electric", "électrique", "circuit", "tableau", "disjoncteur", "différentiel"]):
                        matched = True
                elif "fuite" in t_lower:
                    if any(w in lower for w in ["fuite", "caméra", "infrarouge", "recherche"]):
                        matched = True
                elif any(w in t_lower for w in ["robinet", "mitigeur", "lavabo", "évier"]):
                    if any(w in lower for w in ["robinet", "mitigeur", "grohe", "évier", "lavabo", "colonne"]):
                        matched = True
                elif "débouchage" in t_lower:
                    if any(w in lower for w in ["débouchage", "debouchage", "furet", "engorg"]):
                        matched = True
                elif any(word in lower for word in t_lower.split() if len(word) > 4):
                    matched = True

                if matched:
                    unit_p = float(item.get("unit_price_ht") or item.get("price_ht") or 0.0)
                    cost_p = float(item.get("cost_ht") or 0.0)
                    vat = float(item.get("vat_rate") or 10.0)

                    # PRIORITÉ 1 : Détection d'un prix oral spécifique pour cet équipement
                    # Ex: "chauffe-eau à 850€", "mitigeur pour 180 euros"
                    oral_price_match = re.search(
                        rf"(?:{re.escape(t_lower[:5])}[a-zÀ-ÿ0-9\s]*)\s*(?:à|pour|de|compte)?\s*([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€|euros?)",
                        lower
                    )
                    if oral_price_match:
                        unit_p = float(oral_price_match.group(1).replace(",", "."))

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

        # 6. Dédoublonnage
        unique_items = []
        seen = set()
        for it in detected_items:
            if it["title"] not in seen:
                seen.add(it["title"])
                unique_items.append(it)

        # 7. Fallback si aucune ligne spécifique n'a été détectée
        if not unique_items:
            # Chercher si un montant global a été dicté (ex: "devis pour 450€")
            oral_global = re.search(r"([0-9]+(?:[\.,][0-9]{2})?)\s*(?:€|euros?)", lower)
            forfait_price = float(oral_global.group(1).replace(",", ".")) if oral_global else 350.0
            
            unique_items.append({
                "reference": "FORFAIT-BTP",
                "title": "Travaux et réparations sur site",
                "description": clean_text,
                "unit": "forfait",
                "quantity": 1.0,
                "unit_price_ht": forfait_price,
                "cost_ht": round(forfait_price * 0.40, 2),
                "vat_rate": 10.0,
                "line_total_ht": forfait_price
            })

        # Calculs totaux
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
    f.write(ceo_agent_code)
print("ceo_agent.py mis a jour avec succes !")

# 2. Mise à jour de documents.py
documents_path = os.path.join("app", "routers", "documents.py")
documents_code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel
from typing import Optional, List
from app.database import get_db
from app.agents.ceo_agent import CEOAgent

router = APIRouter(prefix="/documents", tags=["Documents & Ingestion"])
ceo_agent = CEOAgent()

class TextInputSchema(BaseModel):
    raw_text: str

def get_tenant_catalog_and_settings(db: Session, tenant_id: str):
    # 1. Catalogue personnel
    catalog_sql = text("""
        SELECT reference, title, description, unit,
               COALESCE(unit_price_ht, price_ht, 0.0) as unit_price_ht,
               COALESCE(cost_ht, 0.0) as cost_ht,
               COALESCE(vat_rate, 10.0) as vat_rate
        FROM catalog_items
        WHERE (tenant_id = :t OR tenant_id IS NULL)
    """)
    rows = db.execute(catalog_sql, {"t": tenant_id}).mappings().all()
    catalog = [
        {
            "reference": r["reference"] or "",
            "title": r["title"] or "",
            "description": r["description"] or "",
            "unit": r["unit"] or "u",
            "unit_price_ht": float(r["unit_price_ht"] or 0.0),
            "price_ht": float(r["unit_price_ht"] or 0.0),
            "cost_ht": float(r["cost_ht"] or 0.0),
            "vat_rate": float(r["vat_rate"] or 10.0)
        }
        for r in rows
    ]

    # 2. Paramètres de l'artisan (taux horaire, marge cible)
    settings_sql = text("""
        SELECT hourly_rate_ht, margin_target_pct, company_name, trade
        FROM company_settings
        WHERE tenant_id = :t
        LIMIT 1
    """)
    comp = db.execute(settings_sql, {"t": tenant_id}).mappings().first()
    company_info = {
        "hourly_rate_ht": float(comp["hourly_rate_ht"]) if (comp and comp["hourly_rate_ht"]) else 65.0,
        "margin_target_pct": float(comp["margin_target_pct"]) if (comp and comp["margin_target_pct"]) else 35.0,
        "company_name": comp["company_name"] if comp else "Mon Entreprise BTP",
        "trade": comp["trade"] if comp else "BTP"
    }

    return catalog, company_info

@router.post("/process-text")
def process_text_notes(
    data: TextInputSchema,
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    catalog, company_info = get_tenant_catalog_and_settings(db, active_tenant)
    result = ceo_agent.analyze_field_notes(data.raw_text, catalog, company_info)
    return result

@router.post("/process-voice")
def process_voice_notes(
    data: TextInputSchema,
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    catalog, company_info = get_tenant_catalog_and_settings(db, active_tenant)
    result = ceo_agent.analyze_field_notes(data.raw_text, catalog, company_info)
    return result
'''

with open(documents_path, "w", encoding="utf-8") as f:
    f.write(documents_code)
print("documents.py mis a jour avec succes !")
