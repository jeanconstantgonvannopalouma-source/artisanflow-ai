import os
import sys
import json
from sqlalchemy import create_engine, text

DATABASE_URL = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
engine = create_engine(DATABASE_URL)
TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("1. Mise à jour de la base de données Supabase...")
with engine.begin() as conn:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS company_settings (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL UNIQUE,
            company_name VARCHAR(255) DEFAULT 'Mon Entreprise Artisan',
            trade VARCHAR(100) DEFAULT 'Plomberie - Chauffage',
            hourly_rate_ht NUMERIC(10,2) DEFAULT 65.00,
            hourly_rate_cents BIGINT DEFAULT 6500,
            margin_target_pct NUMERIC(5,2) DEFAULT 35.00,
            default_vat_rate NUMERIC(5,2) DEFAULT 10.00,
            address TEXT DEFAULT '15 Rue des Artisans, 75011 Paris',
            phone VARCHAR(50) DEFAULT '01 42 68 00 00',
            email VARCHAR(255) DEFAULT 'contact@artisanflow.fr',
            siren VARCHAR(50) DEFAULT '921 458 712',
            siret VARCHAR(50) DEFAULT '921 458 712 00018',
            rcs_city VARCHAR(100) DEFAULT 'Paris',
            vat_number VARCHAR(50) DEFAULT 'FR 32 921458712',
            decennial_insurance_name VARCHAR(255) DEFAULT 'AXA Assurances Pro',
            decennial_policy VARCHAR(255) DEFAULT 'POL-DEC-8849201',
            decennial_coverage_area VARCHAR(255) DEFAULT 'France Métropolitaine',
            bank_name VARCHAR(100) DEFAULT 'Crédit Agricole',
            iban VARCHAR(100) DEFAULT 'FR76 1820 6002 0001 2345 6789 012',
            bic VARCHAR(20) DEFAULT 'AGRIFRPP',
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        );
    """))

    for col in [
        "trade VARCHAR(100) DEFAULT 'Plomberie - Chauffage'",
        "hourly_rate_ht NUMERIC(10,2) DEFAULT 65.00",
        "margin_target_pct NUMERIC(5,2) DEFAULT 35.00"
    ]:
        try:
            conn.execute(text(f"ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS {col};"))
        except Exception:
            pass

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS catalog_items (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            reference VARCHAR(50),
            title VARCHAR(255) NOT NULL,
            description TEXT DEFAULT '',
            category VARCHAR(50) DEFAULT 'fourniture',
            unit VARCHAR(20) DEFAULT 'u',
            unit_price_ht NUMERIC(10,2) NOT NULL DEFAULT 0.00,
            cost_ht NUMERIC(10,2) DEFAULT 0.00,
            vat_rate NUMERIC(5,2) DEFAULT 10.00,
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        );
    """))

print("✓ Base Supabase prête.")

# 2. Router Settings
settings_file = os.path.join("app", "routers", "settings.py")
with open(settings_file, "w", encoding="utf-8") as f:
    f.write('''from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

router = APIRouter(prefix="/settings", tags=["Paramètres"])
DEFAULT_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

class SettingsUpdate(BaseModel):
    company_name: Optional[str] = "Mon Entreprise"
    trade: Optional[str] = "Plomberie - Chauffage"
    hourly_rate_ht: Optional[float] = 65.0
    margin_target_pct: Optional[float] = 35.0

@router.get("/")
def get_settings(tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT
    res = db.execute(text("""
        SELECT company_name, trade, 
               COALESCE(hourly_rate_ht, 65.0) as hourly_rate_ht, 
               COALESCE(margin_target_pct, 35.0) as margin_target_pct
        FROM company_settings WHERE tenant_id = :t LIMIT 1
    """), {"t": tid}).mappings().first()
    if res:
        return dict(res)
    return {"company_name": "Mon Entreprise", "trade": "Plomberie - Chauffage", "hourly_rate_ht": 65.0, "margin_target_pct": 35.0}

@router.put("/")
def save_settings(payload: SettingsUpdate, tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT
    db.execute(text("""
        INSERT INTO company_settings (tenant_id, company_name, trade, hourly_rate_ht, margin_target_pct, updated_at)
        VALUES (:t, :n, :tr, :hr, :m, NOW())
        ON CONFLICT (tenant_id) DO UPDATE SET
            company_name = EXCLUDED.company_name,
            trade = EXCLUDED.trade,
            hourly_rate_ht = EXCLUDED.hourly_rate_ht,
            margin_target_pct = EXCLUDED.margin_target_pct,
            updated_at = NOW();
    """), {
        "t": tid, 
        "n": payload.company_name or "Mon Entreprise", 
        "tr": payload.trade or "Plomberie", 
        "hr": payload.hourly_rate_ht or 65.0, 
        "m": payload.margin_target_pct or 35.0
    })
    db.commit()
    return {"status": "success", "message": "Paramètres sauvegardés"}
''')
print("✓ Router Settings configuré.")

# 3. Router Catalog
catalog_file = os.path.join("app", "routers", "catalog.py")
with open(catalog_file, "w", encoding="utf-8") as f:
    f.write('''from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

router = APIRouter(prefix="/catalog", tags=["Catalogue"])
DEFAULT_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

class CatalogItemCreate(BaseModel):
    reference: Optional[str] = "REF"
    title: str
    category: Optional[str] = "fourniture"
    unit: Optional[str] = "u"
    unit_price_ht: float
    cost_ht: Optional[float] = 0.0
    vat_rate: Optional[float] = 10.0

@router.get("/")
def list_catalog(tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT
    rows = db.execute(text("""
        SELECT id, reference, title, category, unit, unit_price_ht, cost_ht, vat_rate
        FROM catalog_items WHERE tenant_id = :t ORDER BY title ASC
    """), {"t": tid}).mappings().all()
    items = []
    for r in rows:
        d = dict(r)
        d["id"] = str(d["id"])
        d["unit_price_ht"] = float(d["unit_price_ht"])
        d["cost_ht"] = float(d["cost_ht"] or 0)
        d["vat_rate"] = float(d["vat_rate"] or 10)
        items.append(d)
    return items

@router.post("/")
def add_item(payload: CatalogItemCreate, tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    tid = tenant_id or DEFAULT_TENANT
    item_id = str(uuid.uuid4())
    db.execute(text("""
        INSERT INTO catalog_items (id, tenant_id, reference, title, category, unit, unit_price_ht, cost_ht, vat_rate)
        VALUES (:id, :t, :ref, :title, :cat, :unit, :price, :cost, :vat)
    """), {
        "id": item_id,
        "t": tid,
        "ref": payload.reference,
        "title": payload.title,
        "cat": payload.category,
        "unit": payload.unit,
        "price": payload.unit_price_ht,
        "cost": payload.cost_ht,
        "vat": payload.vat_rate
    })
    db.commit()
    return {"id": item_id, "status": "created"}
''')
print("✓ Router Catalog configuré.")

# 4. Intelligence IA reliée aux réglages de l'artisan
ceo_file = os.path.join("app", "services", "ceo_agent.py")
with open(ceo_file, "w", encoding="utf-8") as f:
    f.write('''import re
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

        m_hours = re.search(r'(\d+(?:[.,]\d{1,2})?)\s*(?:h|heure|heures)\b', lower)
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
                "title": f"Main d\\'œuvre qualifiée ({qty:g}h)",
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
''')
print("✓ Agent IA connecté au profil artisan.")

# 5. Interface Frontend /settings
front_dir = os.path.join("..", "frontend", "src", "app", "settings")
if not os.path.exists(front_dir):
    front_dir = os.path.join("..", "frontend", "app", "settings")
os.makedirs(front_dir, exist_ok=True)

with open(os.path.join(front_dir, "page.tsx"), "w", encoding="utf-8") as f:
    f.write('''"use client";
import React, { useState, useEffect } from "react";
import { Euro, Building2, Save, CheckCircle } from "lucide-react";

export default function SettingsPage() {
  const [settings, setSettings] = useState({ company_name: "", trade: "", hourly_rate_ht: 65, margin_target_pct: 35 });
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/v1/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88")
      .then(res => res.json())
      .then(data => setSettings(data));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await fetch("http://127.0.0.1:8000/api/v1/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings)
    });
    if (res.ok) {
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    }
  };

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 p-8">
      <div className="max-w-2xl mx-auto space-y-6">
        <h1 className="text-2xl font-bold flex items-center gap-2 text-blue-400">
          <Building2 className="w-7 h-7" /> Paramètres de mon Entreprise
        </h1>
        {saved && (
          <div className="p-3 bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 rounded-lg flex items-center gap-2">
            <CheckCircle className="w-5 h-5" /> Vos tarifs ont été enregistrés avec succès !
          </div>
        )}
        <form onSubmit={handleSave} className="bg-slate-800 p-6 rounded-xl border border-slate-700 space-y-4">
          <div>
            <label className="block text-sm text-slate-300 mb-1">Nom de l'Entreprise</label>
            <input type="text" value={settings.company_name || ""} onChange={e => setSettings({...settings, company_name: e.target.value})} className="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-slate-200" />
          </div>
          <div>
            <label className="block text-sm text-slate-300 mb-1">Corps de Métier</label>
            <input type="text" value={settings.trade || ""} onChange={e => setSettings({...settings, trade: e.target.value})} className="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-slate-200" />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-slate-300 mb-1">Mon Taux Horaire (€ HT / h)</label>
              <input type="number" step="0.5" value={settings.hourly_rate_ht} onChange={e => setSettings({...settings, hourly_rate_ht: parseFloat(e.target.value) || 0})} className="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-amber-300 font-bold text-lg" />
            </div>
            <div>
              <label className="block text-sm text-slate-300 mb-1">Ma Marge Cible (%)</label>
              <input type="number" step="1" value={settings.margin_target_pct} onChange={e => setSettings({...settings, margin_target_pct: parseFloat(e.target.value) || 0})} className="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-emerald-300 font-bold text-lg" />
            </div>
          </div>
          <button type="submit" className="w-full bg-blue-600 hover:bg-blue-500 text-white font-medium py-3 rounded-lg flex items-center justify-center gap-2 mt-4">
            <Save className="w-4 h-4" /> Enregistrer mes tarifs
          </button>
        </form>
      </div>
    </div>
  );
}
''')
print("✓ Page Frontend /settings créée.")
print("\n>>> SUCCÈS : Tout est installé et opérationnel !")
