import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";

function getSupabaseKey(): string {
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  const pubKey = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;

  const isValid = (k?: string) =>
    Boolean(k && !["nopublisherkey", "placeholder-key", "TA_CLE_PUBLIQUE", "undefined", ""].includes(k.trim()));

  if (isValid(anonKey)) return anonKey!.trim();
  if (isValid(pubKey)) return pubKey!.trim();
  return anonKey || pubKey || "placeholder-key";
}

export async function createClient() {
  const cookieStore = await cookies();
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL || "https://hcfuovhihjmfcmngfldw.supabase.co";
  const supabaseKey = getSupabaseKey();

  return createServerClient(
    supabaseUrl,
    supabaseKey,
    {
      cookies: {
        getAll() {
          return cookieStore.getAll();
        },
        setAll(cookiesToSet) {
          try {
            cookiesToSet.forEach(({ name, value, options }) => {
              cookieStore.set(name, value, options);
            });
          } catch {
            // Ignored
          }
        },
      },
    }
  );
}
