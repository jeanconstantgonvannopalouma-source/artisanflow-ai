"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabaseClient";

export function useTenant() {
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    async function fetchTenant() {
      try {
        const { data: { user } } = await supabase.auth.getUser();
        if (!user) {
          setTenantId(null);
          setLoading(false);
          return;
        }

        // 1. Regarder dans les métadonnées JWT
        const metaTenant = user.user_metadata?.tenant_id;
        if (metaTenant) {
          setTenantId(metaTenant);
          setLoading(false);
          return;
        }

        // 2. Si absent des métadonnées, interroger public.users
        const { data, error } = await supabase
          .from("users")
          .select("tenant_id")
          .eq("id", user.id)
          .single();

        if (data?.tenant_id) {
          setTenantId(data.tenant_id);
        }
      } catch (err) {
        console.error("Erreur récupération tenant_id:", err);
      } finally {
        setLoading(false);
      }
    }

    fetchTenant();
  }, []);

  return { tenantId, loading };
}
