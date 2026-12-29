"use client";
import { createBrowserClient } from "@supabase/ssr";

function getSupabaseKey(): string {
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  const pubKey = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;

  const isValid = (k?: string) =>
    Boolean(k && !["nopublisherkey", "placeholder-key", "TA_CLE_PUBLIQUE", "undefined", ""].includes(k.trim()));

  if (isValid(anonKey)) return anonKey!.trim();
  if (isValid(pubKey)) return pubKey!.trim();
  return anonKey || pubKey || "placeholder-key";
}

export function createClient() {
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL || "https://hcfuovhihjmfcmngfldw.supabase.co";
  const supabaseKey = getSupabaseKey();
  return createBrowserClient(supabaseUrl, supabaseKey);
}
