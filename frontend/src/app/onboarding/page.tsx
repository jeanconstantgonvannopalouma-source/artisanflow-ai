"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Building2, CheckCircle2, ArrowRight } from "lucide-react";

export default function OnboardingPage() {
  const router = useRouter();
  const [formData, setFormData] = useState({
    company_name: "",
    trade: "Plomberie - Chauffage",
    siret: "",
    address: "",
    phone: "",
    email: "",
    hourly_rate_ht: "65",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await fetch("http://localhost:8000/api/v1/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...formData,
          hourly_rate_ht: parseFloat(formData.hourly_rate_ht) || 65.0,
        }),
      });
      if (!res.ok) throw new Error("Erreur lors de l'enregistrement");
      router.push("/");
    } catch (err: any) {
      setError(err.message || "Une erreur est survenue");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        <Building2 className="mx-auto h-12 w-12 text-blue-600" />
        <h2 className="mt-4 text-3xl font-extrabold text-slate-900">Bienvenue sur ArtisanFlow AI</h2>
        <p className="mt-2 text-sm text-slate-600">Configurez votre entreprise pour commencer à émettre vos devis et factures.</p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-xl">
        <div className="bg-white py-8 px-4 shadow-xl sm:rounded-xl sm:px-10 border border-slate-100">
          {error && <div className="mb-4 bg-red-50 border border-red-200 text-red-600 p-3 rounded-lg text-sm">{error}</div>}
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-slate-700">Nom de l'entreprise</label>
              <input
                type="text"
                required
                value={formData.company_name}
                onChange={(e) => setFormData({ ...formData, company_name: e.target.value })}
                placeholder="Ex: Dupont Rénovation"
                className="mt-1 block w-full border border-slate-300 rounded-lg shadow-sm py-2 px-3 focus:ring-blue-500 focus:border-blue-500 text-sm"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700">Corps de métier</label>
                <select
                  value={formData.trade}
                  onChange={(e) => setFormData({ ...formData, trade: e.target.value })}
                  className="mt-1 block w-full border border-slate-300 rounded-lg shadow-sm py-2 px-3 focus:ring-blue-500 focus:border-blue-500 text-sm"
                >
                  <option value="Plomberie - Chauffage">Plomberie - Chauffage</option>
                  <option value="Électricité">Électricité</option>
                  <option value="Maçonnerie - Gros œuvre">Maçonnerie - Gros œuvre</option>
                  <option value="Peinture - Revêtement">Peinture - Revêtement</option>
                  <option value="Menuiserie">Menuiserie</option>
                  <option value="Rénovation Générale">Rénovation Générale</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">SIRET</label>
                <input
                  type="text"
                  required
                  value={formData.siret}
                  onChange={(e) => setFormData({ ...formData, siret: e.target.value })}
                  placeholder="14 chiffres"
                  className="mt-1 block w-full border border-slate-300 rounded-lg shadow-sm py-2 px-3 focus:ring-blue-500 focus:border-blue-500 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700">Adresse de l'entreprise</label>
              <input
                type="text"
                required
                value={formData.address}
                onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                placeholder="10 Rue de la Paix, 75001 Paris"
                className="mt-1 block w-full border border-slate-300 rounded-lg shadow-sm py-2 px-3 focus:ring-blue-500 focus:border-blue-500 text-sm"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700">Téléphone</label>
                <input
                  type="text"
                  value={formData.phone}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                  placeholder="06 12 34 56 78"
                  className="mt-1 block w-full border border-slate-300 rounded-lg shadow-sm py-2 px-3 focus:ring-blue-500 focus:border-blue-500 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">Taux horaire HT (€)</label>
                <input
                  type="number"
                  step="0.5"
                  value={formData.hourly_rate_ht}
                  onChange={(e) => setFormData({ ...formData, hourly_rate_ht: e.target.value })}
                  className="mt-1 block w-full border border-slate-300 rounded-lg shadow-sm py-2 px-3 focus:ring-blue-500 focus:border-blue-500 text-sm"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex justify-center items-center gap-2 py-3 px-4 border border-transparent rounded-lg shadow-md text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition"
            >
              {loading ? "Enregistrement..." : "Accéder à mon espace ArtisanFlow"}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
