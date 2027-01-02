"use client";

import React, { Suspense } from "react";
import { useTenant } from "@/hooks/useTenant";
import DispatchPlanner from "@/components/DispatchPlanner";
import Header from "@/components/Header";
import { Loader2 } from "lucide-react";

function InterventionsContent() {
  const { tenantId, loading } = useTenant();

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Header tenantId={tenantId || ""} activeTab="planning" onTabChange={() => {}} />
      <main className="max-w-7xl mx-auto px-4 py-8">
        <DispatchPlanner onRefreshNeeded={() => {}} />
      </main>
    </div>
  );
}

export default function InterventionsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-xs text-slate-400">Chargement...</div>}>
      <InterventionsContent />
    </Suspense>
  );
}
