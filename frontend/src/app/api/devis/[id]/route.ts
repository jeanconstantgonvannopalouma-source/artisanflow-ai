import { createClient } from '@supabase/supabase-js';
import { NextResponse } from 'next/server';

// Client admin bypassant le RLS de manière contrôlée
const supabaseAdmin = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.SUPABASE_SERVICE_ROLE_KEY!
);

/* eslint-disable @typescript-eslint/no-unused-vars */
// 1. Récupérer les informations du devis pour le client
export async function GET(
  request: Request,
  { params }: { params: { id: string } }
) {
  const quoteId = params.id;
/* eslint-enable @typescript-eslint/no-unused-vars */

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
}

// 2. Valider et enregistrer la signature électronique
/* eslint-disable @typescript-eslint/no-unused-vars */
export async function POST(
  request: Request,
  { params }: { params: { id: string } }
) {
  const quoteId = params.id;
/* eslint-enable @typescript-eslint/no-unused-vars */
  const body = await request.json();
  const { signatureImage, signerName } = body;

  if (!signatureImage || !signerName) {
    return NextResponse.json(
      { error: 'Nom et signature obligatoires' },
      { status: 400 }
    );
  }

  // Mise à jour atomique : statut 'signed', arrêt des relances, enregistrement signature
  const { error } = await supabaseAdmin
    .from('quotes')
    .update({
      status: 'signed',
      reminders_enabled: false, // Coupe net toutes les relances
      signed_at: new Date().toISOString(),
      signed_by_name: signerName,
      signature_image: signatureImage,
    })
    .eq('id', quoteId);

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }

  return NextResponse.json({ success: true, message: 'Devis signé avec succès' });
}