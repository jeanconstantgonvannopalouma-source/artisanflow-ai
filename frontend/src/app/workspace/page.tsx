"use client";

import React, { useState, Suspense } from 'react';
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
import { useDraftQuoteMigration } from "@/hooks/useDraftQuoteMigration";
import { useTenant } from "@/hooks/useTenant";
import { LayoutDashboard, Users, Calendar, Loader2 } from 'lucide-react';

function WorkspaceContent() {
  useDraftQuoteMigration();
  const { tenantId, loading } = useTenant();
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [activeTab, setActiveTab] = useState<'dashboard' | 'planning' | 'clients'>('dashboard');

  const handleRefresh = () => {
    setRefreshTrigger((prev) => prev + 1);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
        <div className="text-center space-y-3">
          <Loader2 className="w-8 h-8 animate-spin text-blue-600 mx-auto" />
          <p className="text-xs font-bold text-slate-600 uppercase tracking-wider">Ouverture de votre espace BTP...</p>
        </div>
      </div>
    );
  }

  const activeTenantId = tenantId || undefined;

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col font-sans">
      <Header
        tenantId={activeTenantId || ""}
        activeTab={activeTab}
        onTabChange={setActiveTab}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Navigation des Onglets avec Contraste Élevé */}
        <div className="flex border-b border-slate-300 space-x-6">
          <button
            onClick={() => setActiveTab('dashboard')}
            className={`flex items-center gap-2 pb-3 px-2 font-black text-sm border-b-2 transition-all ${
              activeTab === 'dashboard'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-600 hover:text-slate-900'
            }`}
          >
            <LayoutDashboard size={18} />
            <span>Tableau de bord</span>
          </button>

          <button
            onClick={() => setActiveTab('planning')}
            className={`flex items-center gap-2 pb-3 px-2 font-black text-sm border-b-2 transition-all ${
              activeTab === 'planning'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-600 hover:text-slate-900'
            }`}
          >
            <Calendar size={18} />
            <span>Planning Chantiers</span>
          </button>

          <button
            onClick={() => setActiveTab('clients')}
            className={`flex items-center gap-2 pb-3 px-2 font-black text-sm border-b-2 transition-all ${
              activeTab === 'clients'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-600 hover:text-slate-900'
            }`}
          >
            <Users size={18} />
            <span>Répertoire Clients</span>
          </button>
        </div>

        {activeTab === 'dashboard' && (
          <div className="space-y-8 animate-fadeIn">
            <MetricCards tenantId={activeTenantId} />

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              <div className="lg:col-span-2 space-y-8">
                <UploadZone
                  tenantId={activeTenantId}
                  onQuoteCreated={handleRefresh}
                  onProcessed={handleRefresh}
                />
                <QuotesTable
                  tenantId={activeTenantId}
                  refreshTrigger={refreshTrigger}
                  onConverted={handleRefresh}
                />
                <InvoicesTable
                  tenantId={activeTenantId}
                  refreshTrigger={refreshTrigger}
                  onPaid={handleRefresh}
                />
              </div>

              <div className="space-y-8">
                <VatSummaryCard tenantId={activeTenantId} />
                <RemindersQueue
                  tenantId={activeTenantId}
                  refreshTrigger={refreshTrigger}
                />
                <ProfitabilityTracker />
                <CatalogManager />
                <AccountingExport
                  tenantId={activeTenantId}
                  refreshTrigger={refreshTrigger}
                />
              </div>
            </div>
          </div>
        )}

        {activeTab === 'planning' && (
          <div className="animate-fadeIn">
            <DispatchPlanner onRefreshNeeded={handleRefresh} />
          </div>
        )}

        {activeTab === 'clients' && (
          <div className="animate-fadeIn">
            <ClientsHub />
          </div>
        )}
      </main>
    </div>
  );
}

export default function WorkspaceHome() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
          <div className="text-center space-y-3">
            <Loader2 className="w-8 h-8 animate-spin text-blue-600 mx-auto" />
            <p className="text-xs font-bold text-slate-600 uppercase tracking-wider">Chargement du Workspace...</p>
          </div>
        </div>
      }
    >
      <WorkspaceContent />
    </Suspense>
  );
}
