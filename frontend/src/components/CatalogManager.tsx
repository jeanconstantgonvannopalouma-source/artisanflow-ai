"use client";

import React, { useState, useEffect, useRef } from 'react';
import { 
    BookOpen, Plus, UploadCloud, Download, Trash2, 
    Search, CheckCircle2, AlertCircle, RefreshCw, X 
} from 'lucide-react';
import { API_BASE } from '@/services/api';

interface CatalogItem {
    id: string;
    category: string;
    reference: string;
    title: string;
    description: string;
    unit: string;
    price_ht?: number;
    unit_price_ht?: number;
    cost_ht: number;
    vat_rate: number;
    margin_euro?: number;
    margin_rate?: number;
}

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function CatalogManager() {
    const [items, setItems] = useState<CatalogItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [searchTerm, setSearchTerm] = useState("");
    const [selectedCategory, setSelectedCategory] = useState("ALL");
    
    // Modales
    const [showAddModal, setShowAddModal] = useState(false);
    const [showImportModal, setShowImportModal] = useState(false);
    const [importing, setImporting] = useState(false);
    const [importSuccess, setImportSuccess] = useState<string | null>(null);
    const [importError, setImportError] = useState<string | null>(null);

    // Formulaire d'ajout
    const [newTitle, setNewTitle] = useState("");
    const [newCategory, setNewCategory] = useState("Sanitaire & Robinetterie");
    const [newRef, setNewRef] = useState("");
    const [newDesc, setNewDesc] = useState("");
    const [newUnit, setNewUnit] = useState("u");
    const [newPriceHt, setNewPriceHt] = useState("");
    const [newCostHt, setNewCostHt] = useState("");
    const [newVatRate, setNewVatRate] = useState("10.0");

    const fileInputRef = useRef<HTMLInputElement | null>(null);

    const fetchCatalog = async () => {
        try {
            setLoading(true);
            const res = await fetch(`${API_BASE}/catalog/?tenant_id=${TENANT_ID}`);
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
            const res = await fetch(`${API_BASE}/catalog/?tenant_id=${TENANT_ID}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    category: newCategory,
                    reference: newRef || undefined,
                    title: newTitle,
                    description: newDesc,
                    unit: newUnit,
                    unit_price_ht: parseFloat(newPriceHt) || 0,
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

    const handleDeleteItem = async (id: string) => {
        if (!confirm("Voulez-vous vraiment supprimer cet article du catalogue ?")) return;
        try {
            const res = await fetch(`${API_BASE}/catalog/${id}`, { method: "DELETE" });
            if (res.ok) {
                fetchCatalog();
            }
        } catch (err) {
            console.error("Erreur suppression:", err);
        }
    };

    const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        setImporting(true);
        setImportError(null);
        setImportSuccess(null);

        const formData = new FormData();
        formData.append("file", file);

        try {
            const res = await fetch(`${API_BASE}/catalog/import-csv?tenant_id=${TENANT_ID}`, {
                method: "POST",
                body: formData,
            });
            const data = await res.json();
            if (res.ok) {
                setImportSuccess(`✅ ${data.imported_count || 0} articles importés avec succès !`);
                fetchCatalog();
                setTimeout(() => setShowImportModal(false), 2000);
            } else {
                setImportError(data.detail || "Échec de l'importation du fichier.");
            }
        } catch (err) {
            setImportError("Erreur réseau lors de l'import.");
        } finally {
            setImporting(false);
        }
    };

    const handleExportCsv = () => {
        window.open(`${API_BASE}/catalog/export-csv?tenant_id=${TENANT_ID}`, "_blank");
    };

    const categories = ["ALL", ...Array.from(new Set(items.map(i => i.category)))];
    const filteredItems = items.filter(i => {
        const matchesCategory = selectedCategory === "ALL" || i.category === selectedCategory;
        const matchesSearch = (i.title || "").toLowerCase().includes(searchTerm.toLowerCase()) ||
                              (i.reference || "").toLowerCase().includes(searchTerm.toLowerCase()) ||
                              (i.description || "").toLowerCase().includes(searchTerm.toLowerCase());
        return matchesCategory && matchesSearch;
    });

    return (
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden mb-8">
            {/* Header du catalogue */}
            <div className="p-6 bg-slate-900 text-white flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <div className="flex items-center gap-2">
                        <span className="p-2 bg-blue-600/30 text-blue-400 rounded-lg">
                            <BookOpen size={20} />
                        </span>
                        <h2 className="text-xl font-bold tracking-tight">Bibliothèque d'Ouvrages & Grille Tarifaire BTP</h2>
                    </div>
                    <p className="text-xs text-slate-400 mt-1">
                        Catalogue des prestations et fournitures avec marges brutes en direct et intégration automatique aux devis IA.
                    </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                    <button
                        onClick={handleExportCsv}
                        className="inline-flex items-center gap-1.5 bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold px-3 py-2 rounded-xl border border-slate-700 transition"
                    >
                        <Download size={14} /> Exporter (CSV)
                    </button>
                    <button
                        onClick={() => setShowImportModal(true)}
                        className="inline-flex items-center gap-1.5 bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold px-3 py-2 rounded-xl border border-slate-700 transition"
                    >
                        <UploadCloud size={14} /> Importer Catalogue
                    </button>
                    <button
                        onClick={() => setShowAddModal(true)}
                        className="inline-flex items-center gap-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold px-4 py-2 rounded-xl shadow-sm transition"
                    >
                        <Plus size={15} /> Ajouter un Ouvrage
                    </button>
                </div>
            </div>

            {/* Barre de filtres & Recherche */}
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
                <div className="relative w-full sm:w-72">
                    <Search size={14} className="absolute left-3 top-2.5 text-slate-400" />
                    <input
                        type="text"
                        placeholder="Rechercher (ex: chauffe-eau, cuivre...)"
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white"
                    />
                </div>
            </div>

            {/* Tableau des ouvrages */}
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
                            <th className="py-3 px-4 text-center">Action</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 text-xs">
                        {loading ? (
                            <tr><td colSpan={8} className="py-8 text-center text-slate-500">Chargement de la bibliothèque...</td></tr>
                        ) : filteredItems.length === 0 ? (
                            <tr><td colSpan={8} className="py-8 text-center text-slate-500">Aucun ouvrage trouvé pour cette recherche.</td></tr>
                        ) : (
                            filteredItems.map(item => {
                                const priceHt = item.price_ht ?? item.unit_price_ht ?? 0;
                                const costHt = item.cost_ht ?? 0;
                                const marginEuro = item.margin_euro ?? (priceHt - costHt);
                                const marginRate = item.margin_rate ?? (priceHt > 0 ? Math.round((marginEuro / priceHt) * 100) : 0);
                                const isPositive = marginEuro > 0;
                                const isNegative = marginEuro < 0;

                                return (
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
                                            {item.unit === 'u' ? 'Unité' : item.unit === 'h' ? 'Heure' : item.unit === 'forfait' ? 'Forfait' : item.unit}
                                        </td>
                                        <td className="py-3 px-4 text-right font-black text-slate-900">
                                            {priceHt.toFixed(2)} €
                                        </td>
                                        <td className="py-3 px-4 text-right text-slate-500">
                                            {costHt > 0 ? `${costHt.toFixed(2)} €` : '-'}
                                        </td>
                                        <td className="py-3 px-4 text-center">
                                            <div className="inline-flex flex-col items-center">
                                                <span className={`font-bold px-2 py-0.5 rounded text-[11px] ${
                                                    priceHt === 0 
                                                        ? 'bg-slate-100 text-slate-500'
                                                        : marginRate >= 50 
                                                            ? 'bg-emerald-100 text-emerald-800' 
                                                            : marginRate > 0 
                                                                ? 'bg-amber-100 text-amber-800' 
                                                                : 'bg-rose-100 text-rose-800'
                                                }`}>
                                                    {priceHt === 0 ? '0%' : `${marginRate}%`}
                                                </span>
                                                <span className={`text-[10px] font-medium mt-0.5 ${
                                                    isPositive ? 'text-emerald-600' : isNegative ? 'text-rose-500' : 'text-slate-400'
                                                }`}>
                                                    {isPositive ? `+${marginEuro.toFixed(0)}€` : `${marginEuro.toFixed(0)}€`}
                                                </span>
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
                                        <td className="py-3 px-4 text-center">
                                            <button
                                                onClick={() => handleDeleteItem(item.id)}
                                                className="p-1 text-slate-400 hover:text-rose-600 transition"
                                                title="Supprimer cet ouvrage"
                                            >
                                                <Trash2 size={14} />
                                            </button>
                                        </td>
                                    </tr>
                                );
                            })
                        )}
                    </tbody>
                </table>
            </div>

            {/* MODALE IMPORT CSV */}
            {showImportModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
                    <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full overflow-hidden border border-slate-200">
                        <div className="p-4 bg-slate-900 text-white flex justify-between items-center">
                            <h3 className="font-bold text-sm">Importer un Catalogue BTP (CSV)</h3>
                            <button onClick={() => setShowImportModal(false)} className="text-slate-400 hover:text-white">
                                <X size={18} />
                            </button>
                        </div>
                        <div className="p-6 space-y-4">
                            <p className="text-xs text-slate-600">
                                Importez facilement les tarifs de vos fournisseurs (Rexel, Point.P, Cedeo, etc.) au format CSV.
                            </p>
                            
                            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-[11px] text-slate-500 space-y-1">
                                <strong>Colonnes détectées automatiquement :</strong>
                                <div>• Référence, Désignation, Prix_Achat_HT, Prix_Vente_HT, TVA, Unité</div>
                            </div>

                            <input
                                ref={fileInputRef}
                                type="file"
                                accept=".csv"
                                onChange={handleFileUpload}
                                className="hidden"
                            />

                            <button
                                onClick={() => fileInputRef.current?.click()}
                                disabled={importing}
                                className="w-full py-6 rounded-xl border-2 border-dashed border-blue-300 hover:border-blue-500 bg-blue-50/50 hover:bg-blue-50 text-blue-700 font-bold text-xs flex flex-col items-center justify-center gap-2 transition"
                            >
                                {importing ? <RefreshCw size={24} className="animate-spin text-blue-600" /> : <UploadCloud size={28} className="text-blue-600" />}
                                <span>{importing ? "Importation en cours..." : "Cliquez pour choisir un fichier .CSV"}</span>
                            </button>

                            {importSuccess && (
                                <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl flex items-center gap-2 text-xs font-semibold">
                                    <CheckCircle2 size={16} className="text-emerald-600 shrink-0" />
                                    <span>{importSuccess}</span>
                                </div>
                            )}

                            {importError && (
                                <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 rounded-xl flex items-center gap-2 text-xs font-semibold">
                                    <AlertCircle size={16} className="text-rose-600 shrink-0" />
                                    <span>{importError}</span>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            )}

            {/* MODALE AJOUT OUVRAGE */}
            {showAddModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
                    <div className="bg-white rounded-2xl shadow-2xl max-w-lg w-full overflow-hidden border border-slate-200">
                        <div className="p-4 bg-slate-900 text-white flex justify-between items-center">
                            <h3 className="font-bold text-sm">Nouvel Ouvrage au Catalogue</h3>
                            <button onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-white">
                                <X size={18} />
                            </button>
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