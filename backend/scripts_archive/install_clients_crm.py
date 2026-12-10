import os

backend_dir = os.getcwd()
frontend_dir = os.path.abspath(os.path.join(backend_dir, "..", "frontend"))
if not os.path.exists(frontend_dir):
    frontend_dir = os.path.abspath(os.path.join(backend_dir, "frontend"))

clients_comp_path = os.path.join(frontend_dir, "src", "components", "ClientsDirectory.tsx")
page_path = os.path.join(frontend_dir, "src", "app", "page.tsx")

# 1. Création de ClientsDirectory.tsx
clients_content = """
import React, { useState, useEffect } from 'react';
import { Users, Phone, Mail, MapPin, Building2, User, Search, Euro, ArrowUpRight } from 'lucide-react';
import axios from 'axios';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";
const API_BASE = "http://localhost:8000/api/v1";

interface Client {
  id: string;
  name?: string;
  client_name?: string;
  email?: string;
  phone?: string;
  address?: string;
  client_type?: string;
  total_invoiced?: number;
  total_paid?: number;
  balance_due?: number;
}

export default function ClientsDirectory() {
  const [clients, setClients] = useState<Client[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  const fetchClients = async () => {
    try {
      const res = await axios.get(`${API_BASE}/clients/?tenant_id=${TENANT_ID}`);
      const list = Array.isArray(res.data) ? res.data : (res.data.items || []);
      setClients(list);
    } catch (e) {
      console.error("Erreur chargement clients:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClients();
    const handleRefresh = () => fetchClients();
    window.addEventListener('refreshDashboard', handleRefresh);
    return () => window.removeEventListener('refreshDashboard', handleRefresh);
  }, []);

  const filteredClients = clients.filter(c => {
    const name = (c.name || c.client_name || "").toLowerCase();
    const email = (c.email || "").toLowerCase();
    const query = search.toLowerCase();
    return name.includes(query) || email.includes(query);
  });

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse mt-8">
        <div className="h-6 bg-slate-200 rounded w-1/4 mb-4"></div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div className="h-36 bg-slate-100 rounded-xl"></div>
          <div className="h-36 bg-slate-100 rounded-xl"></div>
          <div className="h-36 bg-slate-100 rounded-xl"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden mt-8">
      {/* Header & Recherche */}
      <div className="p-6 border-b border-slate-100 flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-blue-100 text-blue-700 rounded-lg">
            <Users size={22} />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-800">
              Annuaire Clients & Chantiers
            </h3>
            <p className="text-xs text-slate-500">
              Historique des interventions, coordonnées et suivi financier par client
            </p>
          </div>
        </div>

        {/* Barre de recherche */}
        <div className="relative w-full md:w-72">
          <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Rechercher un client..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all placeholder:text-slate-400"
          />
        </div>
      </div>

      {/* Grille des Clients */}
      <div className="p-6">
        {filteredClients.length === 0 ? (
          <div className="text-center py-10 text-slate-400">
            <Users size={36} className="mx-auto text-slate-300 mb-2" />
            <p className="font-medium text-slate-600">Aucun client trouvé</p>
            <p className="text-xs text-slate-400 mt-1">Vos clients créés par devis ou facture apparaîtront ici.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {filteredClients.map((client) => {
              const clientName = client.name || client.client_name || "Client sans nom";
              const isPro = client.client_type?.toLowerCase() === 'professionnel' || client.client_type?.toLowerCase() === 'pro';

              return (
                <div
                  key={client.id}
                  className="bg-white rounded-xl border border-slate-200 hover:border-blue-400 hover:shadow-md transition-all p-5 flex flex-col justify-between"
                >
                  <div>
                    {/* Header Carte Client */}
                    <div className="flex items-start justify-between gap-2 mb-3">
                      <div>
                        <h4 className="font-bold text-slate-900 text-base leading-snug">
                          {clientName}
                        </h4>
                        <span className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full mt-1 ${
                          isPro 
                            ? 'bg-purple-50 text-purple-700 border border-purple-200' 
                            : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        }`}>
                          {isPro ? <Building2 size={11} /> : <User size={11} />}
                          {isPro ? 'Professionnel (B2B)' : 'Particulier'}
                        </span>
                      </div>
                    </div>

                    {/* Coordonnées */}
                    <div className="space-y-2 my-4 text-xs text-slate-600 border-t border-slate-100 pt-3">
                      {client.phone && (
                        <a
                          href={`tel:${client.phone}`}
                          className="flex items-center gap-2 hover:text-blue-600 transition-colors"
                        >
                          <Phone size={14} className="text-slate-400 flex-shrink-0" />
                          <span className="font-mono">{client.phone}</span>
                        </a>
                      )}
                      
                      {client.email && (
                        <a
                          href={`mailto:${client.email}`}
                          className="flex items-center gap-2 hover:text-blue-600 transition-colors truncate"
                          title={client.email}
                        >
                          <Mail size={14} className="text-slate-400 flex-shrink-0" />
                          <span className="truncate">{client.email}</span>
                        </a>
                      )}

                      {client.address && (
                        <div className="flex items-start gap-2">
                          <MapPin size={14} className="text-slate-400 flex-shrink-0 mt-0.5" />
                          <span className="text-slate-500 line-clamp-2">{client.address}</span>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Actions Rapides */}
                  <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
                    <span className="text-slate-400 font-medium">Historique actif</span>
                    <a
                      href={`mailto:${client.email || ''}?subject=Facturation%20Marc%20Plomberie`}
                      className="text-blue-600 font-bold hover:text-blue-800 flex items-center gap-1"
                    >
                      Contacter
                      <ArrowUpRight size={13} />
                    </a>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
"""

with open(clients_comp_path, "w", encoding="utf-8") as f:
    f.write(clients_content.strip())
print(f"OK: Composant cree : {clients_comp_path}")

# 2. Intégration dans page.tsx à la fin de la vue
if os.path.exists(page_path):
    with open(page_path, "r", encoding="utf-8") as f:
        page_code = f.read()

    if "ClientsDirectory" not in page_code:
        # Import
        if "import RemindersList" in page_code:
            page_code = page_code.replace("import RemindersList", "import ClientsDirectory from '@/components/ClientsDirectory';\nimport RemindersList")
        else:
            page_code = "import ClientsDirectory from '@/components/ClientsDirectory';\n" + page_code

        # Placer à la fin du flux principal
        if "<RemindersList />" in page_code:
            page_code = page_code.replace("<RemindersList />", "<RemindersList />\n\n          {/* Annuaire CRM Clients */}\n          <ClientsDirectory />")
        elif "<RemindersList" in page_code:
            idx = page_code.find("<RemindersList")
            end_idx = page_code.find("/>", idx)
            if end_idx != -1:
                page_code = page_code[:end_idx+2] + "\n\n          <ClientsDirectory />" + page_code[end_idx+2:]

        with open(page_path, "w", encoding="utf-8") as f:
            f.write(page_code)
        print(f"OK: ClientsDirectory integre dans {page_path}")
    else:
        print("ClientsDirectory etait deja present.")
