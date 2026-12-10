import os
import pathlib

# Detection de la racine
root = pathlib.Path.cwd()
if root.name in ["backend", "frontend"]:
    root = root.parent

# 1. API Service (Supporte named + default export)
api_ts = """import axios from 'axios';
export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1',
});
export default api;"""

# 2. Header
header_tsx = """"use client";
import React from 'react';
import { DownloadCloud } from 'lucide-react';

export default function Header({ tenantId }) {
  const exportAccounting = () => {
    window.open(`http://localhost:8000/api/v1/accounting/export-csv?tenant_id=${tenantId}`, '_blank');
  };
  return (
    <header className="bg-white border-b border-slate-200 h-16 flex items-center justify-between px-8">
      <div className="flex items-center gap-2">
        <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center text-white font-bold">AF</div>
        <span className="font-bold text-slate-900">ArtisanFlow AI</span>
      </div>
      <button onClick={exportAccounting} className="bg-slate-900 text-white text-xs px-4 py-2 rounded-lg flex items-center gap-2">
        <DownloadCloud size={14} /> Export Comptable
      </button>
    </header>
  );
}"""

# 3. ClientsManager
clients_manager_tsx = """"use client";
import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { Mail, UserCheck, Edit2, Check, X } from 'lucide-react';

export default function ClientsManager({ tenantId }) {
  const [clients, setClients] = useState([]);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({ email: '' });

  const fetchClients = () => {
    api.get(`/clients/?tenant_id=${tenantId}`).then(res => setClients(res.data));
  };

  useEffect(() => { fetchClients(); }, [tenantId]);

  const save = (id) => {
    api.put(`/clients/${id}`, form).then(() => {
      setEditingId(null);
      fetchClients();
    });
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6">
      <div className="flex justify-between mb-6">
        <h2 className="text-xl font-bold">Repertoire Clients</h2>
        <div className="bg-blue-50 text-blue-700 px-3 py-1 rounded-full text-xs font-bold flex items-center gap-2">
          <UserCheck size={14}/> {clients.length} Clients
        </div>
      </div>
      <table className="w-full text-left">
        <tr className="text-xs font-bold text-slate-400 border-b border-slate-100 uppercase">
          <th className="py-3 px-4">Nom</th>
          <th className="py-3 px-4">Email</th>
          <th className="py-3 px-4 text-right">Action</th>
        </tr>
        {clients.map(c => (
          <tr key={c.id} className="border-b border-slate-50">
            <td className="py-4 px-4 font-medium">{c.name}</td>
            <td className="py-4 px-4 text-sm text-slate-600">
              {editingId === c.id ? 
                <input className="border border-blue-400 rounded px-2 py-1 w-full" value={form.email} onChange={e => setForm({email: e.target.value})} /> 
                : (c.email || 'Email manquant')}
            </td>
            <td className="py-4 px-4 text-right">
              {editingId === c.id ? 
                <button onClick={() => save(c.id)} className="text-emerald-600"><Check/></button>
                : <button onClick={() => {setEditingId(c.id); setForm({email: c.email || ''})}} className="text-blue-600 font-bold text-xs">MODIFIER</button>
              }
            </td>
          </tr>
        ))}
      </table>
    </div>
  );
}"""

# 4. Page principal (page.tsx)
page_tsx = """"use client";
import React, { useState } from 'react';
import Header from '@/components/Header';
import MetricCards from '@/components/MetricCards';
import VatSummaryCard from '@/components/VatSummaryCard';
import UploadZone from '@/components/UploadZone';
import QuotesTable from '@/components/QuotesTable';
import InvoicesTable from '@/components/InvoicesTable';
import RemindersQueue from '@/components/RemindersQueue';
import ClientsManager from '@/components/ClientsManager';
import { LayoutDashboard, Users } from 'lucide-react';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function Home() {
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [activeTab, setActiveTab] = useState('dashboard');
  const handleRefresh = () => setRefreshTrigger(prev => prev + 1);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <Header tenantId={TENANT_ID} />
      <main className="max-w-7xl w-full mx-auto px-6 py-8 space-y-8">
        <div className="flex border-b border-slate-200 gap-6">
          <button onClick={() => setActiveTab('dashboard')} className={`pb-3 flex items-center gap-2 font-bold text-sm border-b-2 transition-all ${activeTab === 'dashboard' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-400'}`}>
            <LayoutDashboard size={18}/> TABLEAU DE BORD
          </button>
          <button onClick={() => setActiveTab('clients')} className={`pb-3 flex items-center gap-2 font-bold text-sm border-b-2 transition-all ${activeTab === 'clients' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-400'}`}>
            <Users size={18}/> CLIENTS
          </button>
        </div>
        {activeTab === 'dashboard' ? (
          <>
            <div className="grid grid-cols-4 gap-6">
              <div className="col-span-3"><MetricCards tenantId={TENANT_ID} refreshTrigger={refreshTrigger} /></div>
              <div className="col-span-1"><VatSummaryCard tenantId={TENANT_ID} refreshTrigger={refreshTrigger} /></div>
            </div>
            <UploadZone tenantId={TENANT_ID} onProcessed={handleRefresh} />
            <RemindersQueue tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onUpdated={handleRefresh} />
            <QuotesTable tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onConverted={handleRefresh} />
            <InvoicesTable tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onPaid={handleRefresh} />
          </>
        ) : <ClientsManager tenantId={TENANT_ID} />}
      </main>
    </div>
  );
}"""

# Ecriture des fichiers
files = {
    root / "frontend/src/services/api.ts": api_ts,
    root / "frontend/src/components/Header.tsx": header_tsx,
    root / "frontend/src/components/ClientsManager.tsx": clients_manager_tsx,
    root / "frontend/src/app/page.tsx": page_tsx,
}

for path, content in files.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Repare: {path}")
