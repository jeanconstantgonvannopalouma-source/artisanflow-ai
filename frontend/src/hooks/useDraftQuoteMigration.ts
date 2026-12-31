"use client";

import { useEffect } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { supabase } from "@/lib/supabaseClient";

export function useDraftQuoteMigration() {
  const searchParams = useSearchParams();
  const router = useRouter();

  useEffect(() => {
    const migrateDraft = async () => {
      const draftStr = typeof window !== "undefined" ? localStorage.getItem("artisanflow_guest_draft") : null;
      if (!draftStr) return;

      try {
        const { data: { user } } = await supabase.auth.getUser();
        if (!user) return;

        // Récupérer le tenant de l'utilisateur
        const { data: userData } = await supabase
          .from("users")
          .select("tenant_id")
          .eq("id", user.id)
          .single();

        const tenantId = userData?.tenant_id || user.user_metadata?.tenant_id;
        if (!tenantId) return;

        const draft = JSON.parse(draftStr);

        // 1. Créer ou récupérer le client
        let clientId = null;
        if (draft.clientName) {
          const { data: newClient } = await supabase
            .from("clients")
            .insert({
              tenant_id: tenantId,
              name: draft.clientName,
              email: draft.clientEmail || null,
              address: draft.clientAddress || null,
            })
            .select("id")
            .single();

          if (newClient) clientId = newClient.id;
        }

        // 2. Créer le devis
        const quoteNumber = `DEV-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`;
        const { data: quoteData, error: quoteError } = await supabase
          .from("quotes")
          .insert({
            tenant_id: tenantId,
            client_id: clientId,
            quote_number: quoteNumber,
            status: "draft",
            total_ht: draft.totalHT || 0,
            vat_rate: draft.vatRate || 10,
            total_ttc: draft.totalTTC || 0,
            deposit_percentage: draft.depositPercent || 30,
            deposit_amount: draft.depositAmount || 0,
            site_address: draft.siteAddress || null,
            validity_months: 3,
            reminders_enabled: true,
          })
          .select("id")
          .single();

        if (quoteError || !quoteData) throw quoteError;

        // 3. Insérer les lignes du devis
        if (draft.lines && Array.isArray(draft.lines)) {
          const quoteLines = draft.lines.map((l: any, idx: number) => ({
            quote_id: quoteData.id,
            description: l.description,
            quantity: l.quantity,
            unit: l.unit || "u",
            unit_price_ht: l.unit_price,
            total_ht: l.total_ht,
            position: idx + 1,
          }));

          await supabase.from("quote_lines").insert(quoteLines);
        }

        // 4. Nettoyer le localStorage
        localStorage.removeItem("artisanflow_guest_draft");
        console.log("Devis invité migré avec succès :", quoteData.id);

        // Nettoyer l'URL
        router.replace("/workspace");
      } catch (err) {
        console.error("Erreur lors de la migration du devis invité :", err);
      }
    };

    migrateDraft();
  }, [searchParams, router]);
}
