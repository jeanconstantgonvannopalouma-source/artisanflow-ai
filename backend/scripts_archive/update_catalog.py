import os

catalog_py_path = os.path.join("app", "routers", "catalog.py")

catalog_code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional
from pydantic import BaseModel
import uuid

from app.database import get_db

router = APIRouter(prefix="/api/v1/catalog", tags=["Catalog"])

class CatalogItemCreate(BaseModel):
    reference: Optional[str] = None
    title: str
    description: Optional[str] = None
    category: Optional[str] = "Divers"
    unit: Optional[str] = "U"
    unit_price_ht: float
    cost_ht: Optional[float] = 0.0
    vat_rate: Optional[float] = 10.0

@router.get("/")
def get_catalog_items(
    tenant_id: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    
    query = """
        SELECT id, tenant_id, reference, title, description, category, unit,
               unit_price_ht, cost_ht, vat_rate, created_at
        FROM catalog_items
        WHERE (tenant_id = :tenant_id OR tenant_id IS NULL)
    """
    params = {"tenant_id": active_tenant}
    
    if category and category != "all":
        query += " AND category = :category"
        params["category"] = category
        
    if q:
        query += " AND (title ILIKE :q OR reference ILIKE :q OR description ILIKE :q)"
        params["q"] = f"%{q}%"
        
    query += " ORDER BY category ASC, title ASC"
    
    rows = db.execute(text(query), params).mappings().all()
    
    items = []
    for r in rows:
        price_ht = float(r["unit_price_ht"] or 0.0)
        cost_ht = float(r["cost_ht"] or 0.0)
        margin_euro = round(price_ht - cost_ht, 2)
        margin_rate = round((margin_euro / price_ht * 100), 1) if price_ht > 0 else 0.0
        
        items.append({
            "id": str(r["id"]),
            "tenant_id": str(r["tenant_id"]) if r["tenant_id"] else active_tenant,
            "reference": r["reference"] or "",
            "title": r["title"] or "",
            "description": r["description"] or "",
            "category": r["category"] or "Divers",
            "unit": r["unit"] or "U",
            "unit_price_ht": price_ht,
            "price_ht": price_ht,
            "cost_ht": cost_ht,
            "margin_euro": margin_euro,
            "margin_rate": margin_rate,
            "vat_rate": float(r["vat_rate"] or 10.0),
            "created_at": str(r["created_at"]) if r["created_at"] else None
        })
        
    return items

@router.post("/")
def create_catalog_item(
    item: CatalogItemCreate,
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    item_id = str(uuid.uuid4())
    ref = item.reference or f"ART-{str(uuid.uuid4())[:6].upper()}"
    
    insert_sql = """
        INSERT INTO catalog_items (id, tenant_id, reference, title, description, category, unit, unit_price_ht, cost_ht, vat_rate)
        VALUES (:id, :tenant_id, :reference, :title, :description, :category, :unit, :unit_price_ht, :cost_ht, :vat_rate)
    """
    
    db.execute(text(insert_sql), {
        "id": item_id,
        "tenant_id": active_tenant,
        "reference": ref,
        "title": item.title,
        "description": item.description or "",
        "category": item.category or "Divers",
        "unit": item.unit or "U",
        "unit_price_ht": item.unit_price_ht,
        "cost_ht": item.cost_ht or 0.0,
        "vat_rate": item.vat_rate or 10.0
    })
    db.commit()
    
    price_ht = float(item.unit_price_ht)
    cost_ht = float(item.cost_ht or 0.0)
    margin_euro = round(price_ht - cost_ht, 2)
    margin_rate = round((margin_euro / price_ht * 100), 1) if price_ht > 0 else 0.0
    
    return {
        "id": item_id,
        "reference": ref,
        "title": item.title,
        "category": item.category,
        "unit": item.unit,
        "unit_price_ht": price_ht,
        "price_ht": price_ht,
        "cost_ht": cost_ht,
        "margin_euro": margin_euro,
        "margin_rate": margin_rate,
        "vat_rate": item.vat_rate
    }

@router.delete("/{item_id}")
def delete_catalog_item(item_id: str, db: Session = Depends(get_db)):
    db.execute(text("DELETE FROM catalog_items WHERE id = :id"), {"id": item_id})
    db.commit()
    return {"status": "success", "deleted_id": item_id}
'''

with open(catalog_py_path, "w", encoding="utf-8") as f:
    f.write(catalog_code)

print("catalog.py mis a jour avec succes !")
