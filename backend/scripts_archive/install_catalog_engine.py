import os
import sys

# On ajoute le répertoire backend au chemin Python
sys.path.insert(0, os.path.abspath("."))

from sqlalchemy import text
from app.database import engine

TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("1/4 - Initialisation de la table catalog_items dans Supabase via app.database...")
with engine.connect() as conn:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS catalog_items (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id UUID NOT NULL,
            category VARCHAR(100) NOT NULL,
            reference VARCHAR(50),
            title VARCHAR(255) NOT NULL,
            description TEXT,
            unit VARCHAR(20) DEFAULT 'u',
            price_ht NUMERIC(10, 2) NOT NULL,
            cost_ht NUMERIC(10, 2) DEFAULT 0.0,
            vat_rate NUMERIC(5, 2) DEFAULT 10.0,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
        );
        CREATE INDEX IF NOT EXISTS idx_catalog_tenant ON catalog_items(tenant_id);
    """))
    conn.commit()

    # Vérifier si des articles existent déjà
    res = conn.execute(text("SELECT count(*) FROM catalog_items WHERE tenant_id = :t"), {"t": TENANT_ID}).scalar()
    if res == 0:
        print("   -> Insertion des forfaits et ouvrages standards Marc Plomberie...")
        items = [
            ("Chauffe-eau & Chauffage", "CH-ATL-200", "Forfait Remplacement Chauffe-eau 200L Stéatite Atlantic", "Fourniture et pose d'un ballon 200L vertical mural, groupe de sécurité neuf, raccordement cuivre et évacuation.", "u", 890.00, 390.00, 10.0),
            ("Chauffe-eau & Chauffage", "CH-GRP-SEC", "Remplacement Groupe de Sécurité & Siphon", "Dépose de l'ancien groupe, fourniture et pose d'un groupe NF avec clapet anti-retour et siphon.", "u", 145.00, 32.00, 10.0),
            ("Chauffe-eau & Chauffage", "CH-ENT-GAZ", "Entretien Annuel Chaudière Gaz Condensation", "Nettoyage corps de chauffe, brûleur, contrôle de combustion, mesure CO et remise attestation légale.", "forfait", 135.00, 10.00, 5.5),
            ("Dépannage & Recherche", "DEP-DIAG-CAM", "Recherche de Fuite Non Destructive par Caméra Thermique", "Localisation de canalisation encastrée, contrôle humidité infrarouge et rapport pour assurance.", "forfait", 280.00, 0.00, 10.0),
            ("Dépannage & Recherche", "DEP-DEB-FUR", "Débouchage Mécanique Furet / Haute Pression", "Intervention de dégorgement sur canalisation sanitaire, passage furet et contrôle d'écoulement.", "forfait", 165.00, 5.00, 10.0),
            ("Sanitaire & Robinetterie", "SAN-ROB-GRO", "Remplacement Mitigeur Évier Cuisine Grohe", "Fourniture et pose d'un robinet mitigeur avec flexibles inox et joints neufs.", "u", 195.00, 75.00, 10.0),
            ("Sanitaire & Robinetterie", "SAN-MEC-WC", "Remplacement Mécanisme Chasse d'Eau & Flotteur Geberit", "Démontage réservoir, remplacement joint d'étanchéité cuvette et mécanisme silencieux.", "u", 130.00, 38.00, 10.0),
            ("Main d'œuvre & Déplacement", "MO-HEURE-PL", "Heure de Main d'Œuvre Plombier Qualifié", "Taux horaire pour travaux de plomberie, tuyauterie cuivre et PER.", "h", 65.00, 25.00, 10.0),
            ("Main d'œuvre & Déplacement", "DEP-PARIS-Z1", "Forfait Déplacement Zone 1 (Paris intra-muros / Petite couronne)", "Frais de déplacement et stationnement camionnette d'intervention.", "forfait", 45.00, 8.00, 10.0)
        ]
        for cat, ref, title, desc, unit, price, cost, vat in items:
            conn.execute(text("""
                INSERT INTO catalog_items (id, tenant_id, category, reference, title, description, unit, price_ht, cost_ht, vat_rate)
                VALUES (gen_random_uuid(), :tenant, :cat, :ref, :title, :desc, :unit, :price, :cost, :vat)
            """), {"tenant": TENANT_ID, "cat": cat, "ref": ref, "title": title, "desc": desc, "unit": unit, "price": price, "cost": cost, "vat": vat})
        conn.commit()
        print("   -> 9 ouvrages types ajoutés au catalogue !")
    else:
        print(f"   -> {res} articles déjà configurés dans le catalogue.")

# 2. Création du Router Backend Catalog
print("2/4 - Création du Router API app/routers/catalog.py...")
catalog_router_code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional
from pydantic import BaseModel
from app.database import get_db

router = APIRouter(prefix="/catalog", tags=["Catalog"])

class CatalogItemCreate(BaseModel):
    category: str
    reference: Optional[str] = None
    title: str
    description: Optional[str] = None
    unit: str = "u"
    price_ht: float
    cost_ht: float = 0.0
    vat_rate: float = 10.0

@router.get("/")
def get_catalog_items(
    tenant_id: str = Query(...),
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    sql = "SELECT id, tenant_id, category, reference, title, description, unit, price_ht, cost_ht, vat_rate, is_active FROM catalog_items WHERE tenant_id = :tenant AND is_active = TRUE"
    params = {"tenant": tenant_id}
    if category:
        sql += " AND category = :cat"
        params["cat"] = category
    sql += " ORDER BY category ASC, title ASC"
    
    rows = db.execute(text(sql), params).fetchall()
    return [
        {
            "id": str(r.id),
            "tenant_id": str(r.tenant_id),
            "category": r.category,
            "reference": r.reference or "",
            "title": r.title,
            "description": r.description or "",
            "unit": r.unit,
            "price_ht": float(r.price_ht),
            "cost_ht": float(r.cost_ht or 0.0),
            "vat_rate": float(r.vat_rate),
            "margin_euro": round(float(r.price_ht) - float(r.cost_ht or 0.0), 2),
            "margin_rate": round(((float(r.price_ht) - float(r.cost_ht or 0.0)) / float(r.price_ht)) * 100, 1) if float(r.price_ht) > 0 else 0
        }
        for r in rows
    ]

@router.post("/")
def create_catalog_item(
    item: CatalogItemCreate,
    tenant_id: str = Query(...),
    db: Session = Depends(get_db)
):
    query = text("""
        INSERT INTO catalog_items (tenant_id, category, reference, title, description, unit, price_ht, cost_ht, vat_rate)
        VALUES (:tenant, :cat, :ref, :title, :desc, :unit, :price, :cost, :vat)
        RETURNING id
    """)
    res = db.execute(query, {
        "tenant": tenant_id,
        "cat": item.category,
        "ref": item.reference,
        "title": item.title,
        "desc": item.description,
        "unit": item.unit,
        "price": item.price_ht,
        "cost": item.cost_ht,
        "vat": item.vat_rate
    }).fetchone()
    db.commit()
    return {"status": "success", "id": str(res.id), "message": "Ouvrage ajouté au catalogue"}

@router.delete("/{item_id}")
def delete_catalog_item(item_id: str, db: Session = Depends(get_db)):
    db.execute(text("UPDATE catalog_items SET is_active = FALSE WHERE id = :id"), {"id": item_id})
    db.commit()
    return {"status": "success", "message": "Article désactivé du catalogue"}
'''
with open(os.path.join("app", "routers", "catalog.py"), "w", encoding="utf-8") as f:
    f.write(catalog_router_code)

# Enregistrement dans app/main.py
main_py_path = os.path.join("app", "main.py")
with open(main_py_path, "r", encoding="utf-8") as f:
    main_code = f.read()

if "catalog" not in main_code:
    if "from app.routers import " in main_code:
        main_code = main_code.replace("from app.routers import ", "from app.routers import catalog, ")
        main_code = main_code.replace("app.include_router(interventions.router", "app.include_router(catalog.router, prefix=\"/api/v1\")\napp.include_router(interventions.router")
        with open(main_py_path, "w", encoding="utf-8") as f:
            f.write(main_code)
        print("   -> Router catalog branché dans main.py.")

# 3. Création du composant Frontend CatalogManager.tsx
print("3/4 - Déploiement de l'interface Catalogue d'Ouvrages (CatalogManager.tsx)...")
frontend_dir = os.path.join("..", "frontend", "src", "components")
if not os.path.exists(frontend_dir):
    frontend_dir = os.path.join("frontend", "src", "components")

catalog_component_code = '''"use client";
import React, { useState, useEffect } from 'react';

interface CatalogItem {
    id: string;
    category: string;
    reference: string;
    title: string;
    description: string;
    unit: string;
    price_ht: number;
    cost_ht: number;
    vat_rate: number;
    margin_euro: number;
    margin_rate: number;
}

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function CatalogManager() {
    const [items, setItems] = useState<CatalogItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [searchTerm, setSearchTerm] = useState("");
    const [selectedCategory, setSelectedCategory] = useState("ALL");
    const [showAddModal, setShowAddModal] = useState(false);
    
    // Formulaire nouvel article
    const [newTitle, setNewTitle] = useState("");
    const [newCategory, setNewCategory] = useState("Sanitaire & Robinetterie");
    const [newRef, setNewRef] = useState("");
    const [newDesc, setNewDesc] = useState("");
    const [newUnit, setNewUnit] = useState("u");
    const [newPriceHt, setNewPriceHt] = useState("");
    const [newCostHt, setNewCostHt] = useState("");
    const [newVatRate, setNewVatRate] = useState("10.0");

    const fetchCatalog = async () => {
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/catalog/?tenant_id=${TENANT_ID}`);
            if (res.ok) {
                const data = await res.json();
                setItems(data);
            }
        } catch (e) {
            console.error("Erreur chargement catalogue:", e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchCatalog();
    }, []);

    const handleAddItem = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/catalog/?tenant_id=${TENANT_ID}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    category: newCategory,
                    reference: newRef || undefined,
                    title: newTitle,
                    description: newDesc,
                    unit: newUnit,
                    price_ht: parseFloat(newPriceHt) || 0,
                    cost_ht: parseFloat(newCostHt) || 0,
                    vat_rate: parseFloat(newVatRate) || 10.0
                })
            });
            if (res.ok) {
                setShowAddModal(false);
                setNewTitle("");
                setNewRef("");
                setNewDesc("");
                setNewPriceHt("");
                setNewCostHt("");
                fetchCatalog();
            }
        } catch (err) {
            console.error(err);
        }
    };

    const categories = ["ALL", ...Array.from(new Set(items.map(i => i.category)))];

    const filteredItems = items.filter(i => {
        const matchesCategory = selectedCategory === "ALL" || i.category === selectedCategory;
        const matchesSearch = i.title.toLowerCase().includes(searchTerm.toLowerCase()) || 
                              i.reference.toLowerCase().includes(searchTerm.toLowerCase()) ||
                              i.description.toLowerCase().includes(searchTerm.toLowerCase());
        return matchesCategory && matchesSearch;
    });

    return (
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden mb-8">
            <div className="p-6 bg-slate-900 text-white flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <div className="flex items-center gap-2">
                        <span className="p-2 bg-blue-600/30 text-blue-400 rounded-lg">
                            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                            </svg>
                        </span>
                        <h2 className="text-xl font-bold tracking-tight">Bibliothèque d'Ouvrages & Grille Tarifaire BTP</h2>
                    </div>
                    <p className="text-xs text-slate-400 mt-1">
                        Catalogue des prestations pré-chiffrées de Marc Plomberie avec marges directes et taux de TVA légaux.
                    </p>
                </div>
                <button
                    onClick={() => setShowAddModal(true)}
                    className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-4 py-2.5 rounded-lg shadow-sm transition-colors"
                >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />
                    </svg>
                    Ajouter un Ouvrage / Forfait
                </button>
            </div>

            {/* Barre de filtres et recherche */}
            <div className="p-4 bg-slate-50 border-b border-slate-200 flex flex-col sm:flex-row items-center justify-between gap-3">
                <div className="flex items-center gap-2 overflow-x-auto w-full sm:w-auto pb-2 sm:pb-0">
                    {categories.map(cat => (
                        <button
                            key={cat}
                            onClick={() => setSelectedCategory(cat)}
                            className={`px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap transition-colors ${
                                selectedCategory === cat
                                    ? "bg-blue-600 text-white"
                                    : "bg-white text-slate-600 border border-slate-300 hover:bg-slate-100"
                            }`}
                        >
                            {cat === "ALL" ? "Tous les ouvrages" : cat}
                        </button>
                    ))}
                </div>
                <div className="w-full sm:w-72">
                    <input
                        type="text"
                        placeholder="Rechercher (ex: chauffe-eau, Grohe...)"
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-full px-3 py-1.5 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white"
                    />
                </div>
            </div>

            {/* Table du Catalogue */}
            <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                    <thead>
                        <tr className="bg-slate-100/70 border-b border-slate-200 text-slate-600 text-xs font-semibold uppercase tracking-wider">
                            <th className="py-3 px-4">Réf & Prestation</th>
                            <th className="py-3 px-4">Catégorie</th>
                            <th className="py-3 px-4 text-center">Unité</th>
                            <th className="py-3 px-4 text-right">Prix Vente HT</th>
                            <th className="py-3 px-4 text-right">Achat Matériel</th>
                            <th className="py-3 px-4 text-center">Marge Brute</th>
                            <th className="py-3 px-4 text-center">TVA</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 text-xs">
                        {loading ? (
                            <tr><td colSpan={7} className="py-8 text-center text-slate-500">Chargement de la bibliothèque...</td></tr>
                        ) : filteredItems.length === 0 ? (
                            <tr><td colSpan={7} className="py-8 text-center text-slate-500">Aucun ouvrage trouvé pour cette recherche.</td></tr>
                        ) : (
                            filteredItems.map(item => (
                                <tr key={item.id} className="hover:bg-slate-50 transition-colors">
                                    <td className="py-3 px-4">
                                        <div className="flex items-center gap-2">
                                            {item.reference && (
                                                <span className="font-mono text-[10px] font-bold bg-slate-200 text-slate-700 px-1.5 py-0.5 rounded">
                                                    {item.reference}
                                                </span>
                                            )}
                                            <span className="font-bold text-slate-900">{item.title}</span>
                                        </div>
                                        {item.description && (
                                            <p className="text-slate-500 text-[11px] mt-0.5 line-clamp-1">{item.description}</p>
                                        )}
                                    </td>
                                    <td className="py-3 px-4">
                                        <span className="inline-block px-2 py-0.5 bg-blue-50 text-blue-700 font-medium rounded-full text-[11px] border border-blue-100">
                                            {item.category}
                                        </span>
                                    </td>
                                    <td className="py-3 px-4 text-center text-slate-600 font-medium">
                                        {item.unit === 'u' ? 'Unité' : item.unit === 'h' ? 'Heure' : item.unit}
                                    </td>
                                    <td className="py-3 px-4 text-right font-black text-slate-900">
                                        {item.price_ht.toFixed(2)} €
                                    </td>
                                    <td className="py-3 px-4 text-right text-slate-500">
                                        {item.cost_ht > 0 ? `${item.cost_ht.toFixed(2)} €` : '-'}
                                    </td>
                                    <td className="py-3 px-4 text-center">
                                        <div className="inline-flex flex-col items-center">
                                            <span className={`font-bold px-2 py-0.5 rounded text-[11px] ${
                                                item.margin_rate >= 50 ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'
                                            }`}>
                                                {item.margin_rate}%
                                            </span>
                                            <span className="text-[10px] text-slate-400 font-medium mt-0.5">+{item.margin_euro.toFixed(0)}€</span>
                                        </div>
                                    </td>
                                    <td className="py-3 px-4 text-center">
                                        <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                                            item.vat_rate === 5.5 ? 'bg-indigo-100 text-indigo-700' :
                                            item.vat_rate === 10.0 ? 'bg-purple-100 text-purple-700' : 'bg-slate-200 text-slate-700'
                                        }`}>
                                            {item.vat_rate}%
                                        </span>
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>

            {/* Modal d'ajout d'ouvrage */}
            {showAddModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
                    <div className="bg-white rounded-xl shadow-2xl max-w-lg w-full overflow-hidden border border-slate-200 animate-in fade-in zoom-in duration-150">
                        <div className="p-4 bg-slate-900 text-white flex justify-between items-center">
                            <h3 className="font-bold text-sm">Nouvel Ouvrage au Catalogue</h3>
                            <button onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-white text-lg font-bold">×</button>
                        </div>
                        <form onSubmit={handleAddItem} className="p-6 space-y-4">
                            <div>
                                <label className="block text-xs font-semibold text-slate-700 mb-1">Désignation de la prestation *</label>
                                <input
                                    type="text"
                                    required
                                    placeholder="Ex: Remplacement Robinet Flotteur Siamp"
                                    value={newTitle}
                                    onChange={(e) => setNewTitle(e.target.value)}
                                    className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500"
                                />
                            </div>
                            <div className="grid grid-cols-2 gap-3">
                                <div>
                                    <label className="block text-xs font-semibold text-slate-700 mb-1">Catégorie</label>
                                    <select
                                        value={newCategory}
                                        onChange={(e) => setNewCategory(e.target.value)}
                                        className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 bg-white"
                                    >
                                        <option value="Sanitaire & Robinetterie">Sanitaire & Robinetterie</option>
                                        <option value="Chauffe-eau & Chauffage">Chauffe-eau & Chauffage</option>
                                        <option value="Dépannage & Recherche">Dépannage & Recherche</option>
                                        <option value="Main d'œuvre & Déplacement">Main d'œuvre & Déplacement</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="block text-xs font-semibold text-slate-700 mb-1">Référence interne</label>
                                    <input
                                        type="text"
                                        placeholder="Ex: SAN-FLOT-01"
                                        value={newRef}
                                        onChange={(e) => setNewRef(e.target.value)}
                                        className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500"
                                    />
                                </div>
                            </div>
                            <div>
                                <label className="block text-xs font-semibold text-slate-700 mb-1">Description détaillée (apparaîtra sur les devis)</label>
                                <textarea
                                    rows={2}
                                    placeholder="Détail des pièces fournies et main d'œuvre..."
                                    value={newDesc}
                                    onChange={(e) => setNewDesc(e.target.value)}
                                    className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500"
                                />
                            </div>
                            <div className="grid grid-cols-3 gap-3">
                                <div>
                                    <label className="block text-xs font-semibold text-slate-700 mb-1">Prix Vente HT (€) *</label>
                                    <input
                                        type="number"
                                        step="0.01"
                                        required
                                        placeholder="120.00"
                                        value={newPriceHt}
                                        onChange={(e) => setNewPriceHt(e.target.value)}
                                        className="w-full px-3 py-2 text-xs border rounded-lg font-bold focus:ring-2 focus:ring-blue-500"
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs font-semibold text-slate-700 mb-1">Achat Matériel HT (€)</label>
                                    <input
                                        type="number"
                                        step="0.01"
                                        placeholder="35.00"
                                        value={newCostHt}
                                        onChange={(e) => setNewCostHt(e.target.value)}
                                        className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500"
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs font-semibold text-slate-700 mb-1">Taux TVA</label>
                                    <select
                                        value={newVatRate}
                                        onChange={(e) => setNewVatRate(e.target.value)}
                                        className="w-full px-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-blue-500 bg-white font-bold"
                                    >
                                        <option value="10.0">10% (Rénovation)</option>
                                        <option value="5.5">5.5% (Énergie)</option>
                                        <option value="20.0">20% (Neuf/Matériel)</option>
                                    </select>
                                </div>
                            </div>
                            <div className="flex justify-end gap-2 pt-3 border-t">
                                <button
                                    type="button"
                                    onClick={() => setShowAddModal(false)}
                                    className="px-4 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-lg"
                                >
                                    Annuler
                                </button>
                                <button
                                    type="submit"
                                    className="px-4 py-2 text-xs bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-lg shadow-sm"
                                >
                                    Enregistrer l'ouvrage
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
}
'''
with open(os.path.join(frontend_dir, "CatalogManager.tsx"), "w", encoding="utf-8") as f:
    f.write(catalog_component_code)

# 4. Intégration de CatalogManager dans frontend/src/app/page.tsx
print("4/4 - Intégration dans le Dashboard page.tsx...")
page_path = os.path.join("..", "frontend", "src", "app", "page.tsx")
if not os.path.exists(page_path):
    page_path = os.path.join("frontend", "src", "app", "page.tsx")

with open(page_path, "r", encoding="utf-8") as f:
    page_code = f.read()

if "CatalogManager" not in page_code:
    page_code = page_code.replace('import ProfitabilityTracker', 'import CatalogManager from "../components/CatalogManager";\nimport ProfitabilityTracker')
    page_code = page_code.replace('<ProfitabilityTracker />', '<CatalogManager />\n          <ProfitabilityTracker />')
    with open(page_path, "w", encoding="utf-8") as f:
        f.write(page_code)
    print("   -> CatalogManager intégré avec succès dans page.tsx.")

print("\n🚀 SUCCÈS TOTAL : La Bibliothèque d'Ouvrages BTP de Marc Plomberie est active !")
