"use client";

import React, { useEffect, useState } from "react";
import { Euro, Clock, FileText, Bell } from "lucide-react";
import { api } from "@/services/api";

export interface DashboardMetrics {
  total_revenue?: number;
  revenue?: number;
  total_ca_ht?: number;
  total_ca?: number;
  unpaid_total?: number;
  unpaid?: number;
  pending_amount?: number;
  active_quotes?: number;
  quotes_count?: number;
  quotes_total?: number;
  pending_reminders?: number;
  reminders_count?: number;
}

interface MetricCardsProps {
  tenantId?: string;
  refreshTrigger?: number;
  metrics?: any;
  loading?: boolean;
}

export function MetricCards({
  tenantId = "1f6bab05-2753-49da-a452-1c4ee6ea9a88",
  refreshTrigger = 0,
  metrics: propMetrics,
  loading: propLoading,
}: MetricCardsProps = {}) {
  const [internalMetrics, setInternalMetrics] = useState<DashboardMetrics | null>(null);
  const [internalLoading, setInternalLoading] = useState(false);

  useEffect(() => {
    if (!propMetrics) {
      setInternalLoading(true);
      api.get(`/dashboard/metrics?tenant_id=${tenantId}`)
        .then((res) => setInternalMetrics(res.data))
        .catch((err) => console.error("Erreur metrics:", err))
        .finally(() => setInternalLoading(false));
    }
  }, [propMetrics, tenantId, refreshTrigger]);

  const data = propMetrics || internalMetrics || {};
  const revenue = data.total_revenue ?? data.revenue ?? data.total_ca ?? 0;
  const unpaid = data.unpaid_total ?? data.unpaid ?? data.pending_amount ?? 0;
  const quotesCount = data.active_quotes ?? data.quotes_count ?? 0;
  const quotesTotal = data.quotes_total ?? 0;
  const remindersCount = data.pending_reminders ?? data.reminders_count ?? 0;

  const formattedQuotesTotal = typeof quotesTotal === "number"
    ? quotesTotal.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    : quotesTotal;

  const cards = [
    {
      title: "Chiffre d'Affaires",
      val: revenue,
      unit: "€",
      isCurrency: true,
      icon: Euro,
      color: "bg-emerald-500",
      sub: "Encaissé TTC"
    },
    {
      title: "Impayés",
      val: unpaid,
      unit: "€",
      isCurrency: true,
      icon: Clock,
      color: "bg-amber-500",
      sub: "À recouvrer"
    },
    {
      title: "Devis en cours",
      val: quotesCount,
      unit: "",
      isCurrency: false,
      icon: FileText,
      color: "bg-blue-500",
      sub: `${formattedQuotesTotal} € total`
    },
    {
      title: "Relances",
      val: remindersCount,
      unit: "",
      isCurrency: false,
      icon: Bell,
      color: "bg-violet-500",
      sub: "À valider"
    },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
      {cards.map((c, i) => {
        const formattedVal = typeof c.val === "number"
          ? (c.isCurrency
              ? c.val.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
              : c.val.toLocaleString("fr-FR", { minimumFractionDigits: 0, maximumFractionDigits: 0 })
            )
          : c.val;

        return (
          <div key={i} className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm hover:shadow-md transition-shadow">
            <div className="flex justify-between items-start">
              <div>
                <p className="text-xs font-medium text-slate-500 uppercase">{c.title}</p>
                <h3 className="text-2xl font-bold text-slate-900 mt-1">
                  {formattedVal} {c.unit}
                </h3>
                <p className="text-xs text-slate-400 mt-1">{c.sub}</p>
              </div>
              <div className={`${c.color} p-2 rounded-lg text-white`}>
                <c.icon size={20} />
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default MetricCards;
