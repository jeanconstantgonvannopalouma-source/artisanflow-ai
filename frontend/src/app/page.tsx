"use client";
import React, { useState } from 'react';
import Header from '@/components/Header';
import MetricCards from '@/components/MetricCards';
import VatSummaryCard from '@/components/VatSummaryCard';
import UploadZone from '@/components/UploadZone';
import CatalogManager from '@/components/CatalogManager';
import ProfitabilityTracker from '@/components/ProfitabilityTracker';
import AccountingExport from '@/components/AccountingExport';
import QuotesTable from '@/components/QuotesTable';
import InvoicesTable from '@/components/InvoicesTable';
import RemindersQueue from '@/components/RemindersQueue';
import ClientsHub from '@/components/ClientsHub';
import DispatchPlanner from '@/components/DispatchPlanner';
import { LayoutDashboard, Users, Calendar } from 'lucide-react';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function Home() {
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [activeTab, setActiveTab] = useState<'dashboard' | 'planning' | 'clients'>('dashboard');

  const handleRefresh = () => {
    setRefreshTrigger((prev) => prev + 1);
  };

  return (
    <div className="min-h-screen bg-slate-50/50 flex flex-col font-sans">
      {/* Header synchronisé avec navigation & modale paramètres */}
      <Header 
        tenantId={TENANT_ID} 
        activeTab={activeTab} 
        onTabChange={setActiveTab} 
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Navigation principale BTP par Onglets */}
        <div className="flex border-b border-slate-200 space-x-6">
          <button
            onClick={() => setActiveTab('dashboard')}
            className={`flex items-center gap-2 pb-3 px-1 font-bold text-sm border-b-2 transition-all ${
              activeTab === 'dashboard'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <LayoutDashboard size={18} />
            Tableau de Bord & Facturation
          </button>
          
          <button
            onClick={() => setActiveTab('planning')}
            className={`flex items-center gap-2 pb-3 px-1 font-bold text-sm border-b-2 transition-all ${
              activeTab === 'planning'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Calendar size={18} />
            Planning & Tournée Chantier
          </button>

          <button
            onClick={() => setActiveTab('clients')}
            className={`flex items-center gap-2 pb-3 px-1 font-bold text-sm border-b-2 transition-all ${
              activeTab === 'clients'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Users size={18} />
            Hub Clients 360°
          </button>
        </div>

        {/* VUE 1 : TABLEAU DE BORD & FACTURATION */}
        {activeTab === 'dashboard' && (
          <>
            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 items-start">
              <div className="lg:col-span-3">
                <AccountingExport />
                <MetricCards tenantId={TENANT_ID} refreshTrigger={refreshTrigger} />
              </div>
              <div className="lg:col-span-1">
                <VatSummaryCard tenantId={TENANT_ID} refreshTrigger={refreshTrigger} />
              </div>
            </div>

            {/* Zone Dictaphone & Upload */}
            <UploadZone tenantId={TENANT_ID} onProcessed={handleRefresh} />

            {/* Suivi Rentabilité & Catalogue BTP */}
            <CatalogManager />
            <ProfitabilityTracker />

            {/* Tables Devis, Factures, Relances */}
            <div className="grid grid-cols-1 gap-8">
              <RemindersQueue tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onUpdated={handleRefresh} />
              <QuotesTable tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onConverted={handleRefresh} />
              <InvoicesTable tenantId={TENANT_ID} refreshTrigger={refreshTrigger} onPaid={handleRefresh} />
            </div>
          </>
        )}

        {/* VUE 2 : PLANNING & TOURNÉE CHANTIER */}
        {activeTab === 'planning' && (
          <DispatchPlanner onRefreshNeeded={handleRefresh} />
        )}

        {/* VUE 3 : HUB CLIENTS 360° */}
        {activeTab === 'clients' && (
          <ClientsHub />
        )}
      </main>
    </div>
  );
}
