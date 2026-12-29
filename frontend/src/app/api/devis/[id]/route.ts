import { createClient } from '@supabase/supabase-js';
import { NextRequest, NextResponse } from 'next/server';

// Empêche Next.js de pré-rendre cette route lors du build Vercel
export const dynamic = 'force-dynamic';

function getSupabaseAdmin() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL || 'https://dummy.supabase.co';
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || 'dummy-key';
  return createClient(url, key);
}

// 1. Récupération des données du devis (GET)
export async function GET(
  request: NextRequest,
  context: { params: Promise<{ id: string }> }
) {
  try {
    const { id: quoteId } = await context.params;
    const supabaseAdmin = getSupabaseAdmin();

    const { data: quote, error } = await supabaseAdmin
      .from('quotes')
      .select(`
        id,
        quote_number,
        amount_ttc_cents,
        total_ttc,
        status,
        signed_at,
        created_at,
        client_email,
        tenants (
          company_name,
          artisan_email
        ),
        clients (
          name,
          email
        )
      `)
      .eq('id', quoteId)
      .single();

    if (error || !quote) {
      return NextResponse.json({ error: 'Devis introuvable' }, { status: 404 });
    }

    return NextResponse.json({ quote });
  } catch (err: any) {
    return NextResponse.json({ error: err.message }, { status: 500 });
  }
}

// 2. Enregistrement de la signature + Notification Artisan (POST)
export async function POST(
  request: NextRequest,
  context: { params: Promise<{ id: string }> }
) {
  try {
    const { id: quoteId } = await context.params;
    const { signatureImage, signerName } = await request.json();

    if (!signatureImage || !signerName) {
      return NextResponse.json({ error: 'Signature et nom requis' }, { status: 400 });
    }

    const supabaseAdmin = getSupabaseAdmin();

    // A. Mise à jour du devis dans Supabase
    const { data: updatedQuote, error } = await supabaseAdmin
      .from('quotes')
      .update({
        status: 'signed',
        reminders_enabled: false, // Coupe immédiatement les relances
        signed_at: new Date().toISOString(),
        signed_by_name: signerName,
        signature_image: signatureImage,
      })
      .eq('id', quoteId)
      .select(`
        quote_number,
        amount_ttc_cents,
        total_ttc,
        tenants (
          company_name,
          artisan_email
        )
      `)
      .single();

    if (error) {
      return NextResponse.json({ error: error.message }, { status: 500 });
    }

    // B. Envoi d'un email de notification à l'artisan via Resend
    const tenantData = updatedQuote?.tenants as any;
    const artisanEmail = tenantData?.artisan_email || 'contact@artisanflow-ai.fr';
    const resendKey = process.env.RESEND_API_KEY;

    if (resendKey && artisanEmail) {
      const amountStr = updatedQuote.amount_ttc_cents 
        ? `${(updatedQuote.amount_ttc_cents / 100).toFixed(2)} €` 
        : `${updatedQuote.total_ttc || 0} €`;

      try {
        await fetch('https://api.resend.com/emails', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${resendKey}`,
          },
          body: JSON.stringify({
            from: `ArtisanFlow <relances@artisanflow-ai.fr>`,
            to: [artisanEmail],
            subject: `🎉 Devis ${updatedQuote.quote_number} SIGNÉ par ${signerName} !`,
            html: `
              <div style="font-family: sans-serif; padding: 20px; color: #0f172a;">
                <h2 style="color: #16a34a;">Excellente nouvelle ! Devis validé</h2>
                <p>Le devis <strong>${updatedQuote.quote_number}</strong> d'un montant de <strong>${amountStr}</strong> vient d'être signé électroniquement par <strong>${signerName}</strong>.</p>
                <p style="background: #f1f5f9; padding: 12px; border-radius: 8px;">
                  ✅ <strong>Action automatique :</strong> Toutes les relances d'emails pour ce devis ont été définitivement coupées.
                </p>
                <p style="color: #64748b; font-size: 13px;">Vous pouvez contacter votre client pour planifier l'intervention et le démarrage du chantier.</p>
              </div>
            `,
          }),
        });
      } catch (e) {
        console.error("Erreur envoi email artisan:", e);
      }
    }

    return NextResponse.json({ success: true, message: 'Devis validé et signé avec succès' });
  } catch (err: any) {
    return NextResponse.json({ error: err.message }, { status: 500 });
  }
}