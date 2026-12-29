import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2.39.0";

const RESEND_API_KEY = Deno.env.get("RESEND_API_KEY");
const SUPABASE_URL = Deno.env.get("SUPABASE_URL");
const SUPABASE_SERVICE_ROLE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
};

function formatEuros(amountCents: number | null, amountNumeric?: number | null): string {
  if (amountCents !== null && amountCents !== undefined) {
    const euros = Number(amountCents) / 100;
    return new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" }).format(euros);
  }
  if (amountNumeric !== null && amountNumeric !== undefined) {
    return new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" }).format(Number(amountNumeric));
  }
  return "0,00 €";
}

function getQuoteEmailTemplate(data: {
  clientName: string;
  artisanName: string;
  quoteNumber: string;
  amount: string;
  step: "J+3" | "J+8" | "J+15";
  quoteId: string;
}): { subject: string; html: string } {
  const { clientName, artisanName, quoteNumber, amount, step, quoteId } = data;
  const signatureUrl = `https://artisanflow-ai.fr/devis/${quoteId}`;

  let title = "";
  let message = "";
  let subject = "";

  if (step === "J+3") {
    subject = `Suivi de votre devis ${quoteNumber} - ${artisanName}`;
    title = `Avez-vous bien reçu notre devis ?`;
    message = `Nous vous avons transmis récemment notre proposition commerciale d'un montant de <strong>${amount}</strong>. Nous souhaitions nous assurer que vous l'avez bien reçue et restons à votre entière disposition pour répondre à vos questions techniques.`;
  } else if (step === "J+8") {
    subject = `Votre projet avec ${artisanName} - Devis ${quoteNumber}`;
    title = `Des questions sur votre projet de travaux ?`;
    message = `Nous revenons vers vous concernant le devis <strong>${quoteNumber}</strong> d'un montant de <strong>${amount}</strong>. Des ajustements techniques ou de planning sont tout à fait envisageables selon vos contraintes.`;
  } else {
    subject = `Clôture planning : Devis ${quoteNumber} - ${artisanName}`;
    title = `Dernière relance avant clôture du planning`;
    message = `Notre planning d'interventions pour les prochaines semaines est en cours de finalisation. Afin de vous réserver un créneau de chantier pour le devis <strong>${quoteNumber}</strong> (<strong>${amount}</strong>), merci de nous faire part de votre retour.`;
  }

  const html = `
  <!DOCTYPE html>
  <html>
  <head><meta charset="utf-8"></head>
  <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b;">
    <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; overflow: hidden; border: 1px solid #e2e8f0;">
      <div style="background-color: #0f172a; padding: 24px; text-align: center;">
        <h1 style="color: #ffffff; margin: 0; font-size: 20px; font-weight: 700;">${artisanName}</h1>
      </div>
      <div style="padding: 32px 24px;">
        <p style="font-size: 16px; margin-top: 0;">Bonjour ${clientName},</p>
        <h2 style="font-size: 18px; color: #0f172a; margin-top: 16px;">${title}</h2>
        <p style="font-size: 15px; line-height: 1.6; color: #475569;">${message}</p>
        <div style="background-color: #f1f5f9; border-radius: 8px; padding: 16px; margin: 24px 0; border-left: 4px solid #f97316;">
          <p style="margin: 0; font-size: 14px; color: #64748b;">Référence : <strong>${quoteNumber}</strong></p>
          <p style="margin: 8px 0 0 0; font-size: 18px; font-weight: 700; color: #0f172a;">Montant TTC : ${amount}</p>
        </div>
        <div style="text-align: center; margin-top: 32px;">
          <a href="${signatureUrl}" style="background-color: #f97316; color: #ffffff; text-decoration: none; padding: 14px 30px; border-radius: 8px; font-weight: 700; font-size: 15px; display: inline-block;">Consulter & Signer le Devis</a>
        </div>
      </div>
      <div style="background-color: #f8fafc; padding: 16px 24px; border-top: 1px solid #e2e8f0; text-align: center;">
        <p style="font-size: 12px; color: #94a3b8; margin: 0;">Email envoyé via ArtisanFlow pour le compte de ${artisanName}.</p>
      </div>
    </div>
  </body>
  </html>
  `;
  return { subject, html };
}

function getInvoiceEmailTemplate(data: {
  clientName: string;
  artisanName: string;
  invoiceNumber: string;
  amount: string;
  step: "J+3" | "J+10";
}): { subject: string; html: string } {
  const { clientName, artisanName, invoiceNumber, amount, step } = data;

  let title = "";
  let message = "";
  let subject = "";

  if (step === "J+3") {
    subject = `Rappel : Facture ${invoiceNumber} en attente - ${artisanName}`;
    title = `Rappel amical de règlement`;
    message = `Sauf erreur ou retard de transmission bancaire, nous constatons que la facture <strong>${invoiceNumber}</strong> d'un montant de <strong>${amount}</strong> est arrivée à échéance. Nous vous remercions de bien vouloir procéder à son règlement dans les meilleurs délais.`;
  } else {
    subject = `URGENT : 2ème rappel facture ${invoiceNumber} - ${artisanName}`;
    title = `Deuxième rappel de paiement`;
    message = `Malgré notre précédent message, le règlement de la facture <strong>${invoiceNumber}</strong> d'un montant de <strong>${amount}</strong> ne nous est pas parvenu. Nous vous prions de régulariser la situation dès réception de ce message.`;
  }

  const html = `
  <!DOCTYPE html>
  <html>
  <head><meta charset="utf-8"></head>
  <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b;">
    <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; overflow: hidden; border: 1px solid #e2e8f0;">
      <div style="background-color: #0f172a; padding: 24px; text-align: center;">
        <h1 style="color: #ffffff; margin: 0; font-size: 20px; font-weight: 700;">${artisanName}</h1>
      </div>
      <div style="padding: 32px 24px;">
        <p style="font-size: 16px; margin-top: 0;">Bonjour ${clientName},</p>
        <h2 style="font-size: 18px; color: #dc2626; margin-top: 16px;">${title}</h2>
        <p style="font-size: 15px; line-height: 1.6; color: #475569;">${message}</p>
        <div style="background-color: #fef2f2; border-radius: 8px; padding: 16px; margin: 24px 0; border-left: 4px solid #dc2626;">
          <p style="margin: 0; font-size: 14px; color: #991b1b;">Facture : <strong>${invoiceNumber}</strong></p>
          <p style="margin: 8px 0 0 0; font-size: 18px; font-weight: 700; color: #7f1d1d;">Montant dû : ${amount}</p>
        </div>
      </div>
      <div style="background-color: #f8fafc; padding: 16px 24px; border-top: 1px solid #e2e8f0; text-align: center;">
        <p style="font-size: 12px; color: #94a3b8; margin: 0;">Email envoyé via ArtisanFlow pour le compte de ${artisanName}.</p>
      </div>
    </div>
  </body>
  </html>
  `;
  return { subject, html };
}

serve(async (req) => {
  if (req.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }

  try {
    if (!RESEND_API_KEY) {
      throw new Error("Variable d'environnement RESEND_API_KEY manquante.");
    }

    const supabase = createClient(SUPABASE_URL!, SUPABASE_SERVICE_ROLE_KEY!);
    const now = new Date();
    const sentResults = [];

    // 1. Récupération des devis éligibles
    const { data: quotes, error: quotesError } = await supabase
      .from("quotes")
      .select(`
        id,
        quote_number,
        amount_ttc_cents,
        total_ttc,
        client_email,
        created_at,
        tenant_id,
        reminders_enabled,
        tenants (
          company_name,
          artisan_email
        )
      `)
      .not("client_email", "is", null)
      .not("status", "in", '("signed","refused","payee","paid","signe","refuse")');

    if (quotesError) console.error("Erreur quotes:", quotesError);

    if (quotes) {
      for (const quote of quotes) {
        // Disjoncteur manuel : si désactivé par l'artisan, on ignore
        if (quote.reminders_enabled === false) {
          continue;
        }

        const createdAt = new Date(quote.created_at);
        const daysDiff = Math.floor((now.getTime() - createdAt.getTime()) / (1000 * 3600 * 24));

        let step: "J+3" | "J+8" | "J+15" | null = null;
        if (daysDiff >= 15) step = "J+15";
        else if (daysDiff >= 8) step = "J+8";
        else if (daysDiff >= 3) step = "J+3";

        if (!step) continue;

        // Anti-doublon
        const { data: existingReminder } = await supabase
          .from("reminders")
          .select("id")
          .eq("reference_id", quote.id)
          .eq("step_key", `quote_${step}`)
          .maybeSingle();

        if (existingReminder) continue;

        const artisanCompany = quote.tenants?.company_name || "Artisan BTP";
        const artisanEmail = quote.tenants?.artisan_email || "contact@artisanflow-ai.fr";
        const formattedAmount = formatEuros(quote.amount_ttc_cents, quote.total_ttc);

        // Appel du template avec l'ID du devis pour le lien de signature direct
        const template = getQuoteEmailTemplate({
          clientName: "Client",
          artisanName: artisanCompany,
          quoteNumber: quote.quote_number || "Devis",
          amount: formattedAmount,
          step,
          quoteId: quote.id,
        });

        const resendRes = await fetch("https://api.resend.com/emails", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${RESEND_API_KEY}`,
          },
          body: JSON.stringify({
            from: `${artisanCompany} <relances@artisanflow-ai.fr>`,
            to: [quote.client_email],
            reply_to: artisanEmail,
            subject: template.subject,
            html: template.html,
          }),
        });

        if (resendRes.ok) {
          await supabase.from("reminders").insert({
            tenant_id: quote.tenant_id,
            reference_id: quote.id,
            type: "quote",
            step_key: `quote_${step}`,
            sent_to: quote.client_email,
            status: "sent",
          });
          sentResults.push({ type: "quote", id: quote.id, step });
        }
      }
    }

    // 2. Récupération des factures éligibles
    const { data: invoices, error: invoicesError } = await supabase
      .from("invoices")
      .select(`
        id,
        invoice_number,
        amount_ttc_cents,
        due_date,
        client_email,
        tenant_id,
        reminders_enabled,
        tenants (
          company_name,
          artisan_email
        )
      `)
      .not("client_email", "is", null)
      .not("due_date", "is", null)
      .not("status", "in", '("payee","paid","payée","settled")');

    if (invoicesError) console.error("Erreur invoices:", invoicesError);

    if (invoices) {
      for (const invoice of invoices) {
        // Disjoncteur manuel : si désactivé par l'artisan, on ignore
        if (invoice.reminders_enabled === false) {
          continue;
        }

        const dueDate = new Date(invoice.due_date);
        const daysOverdue = Math.floor((now.getTime() - dueDate.getTime()) / (1000 * 3600 * 24));

        let step: "J+3" | "J+10" | null = null;
        if (daysOverdue >= 10) step = "J+10";
        else if (daysOverdue >= 3) step = "J+3";

        if (!step) continue;

        // Anti-doublon
        const { data: existingReminder } = await supabase
          .from("reminders")
          .select("id")
          .eq("reference_id", invoice.id)
          .eq("step_key", `invoice_${step}`)
          .maybeSingle();

        if (existingReminder) continue;

        const artisanCompany = invoice.tenants?.company_name || "Artisan BTP";
        const artisanEmail = invoice.tenants?.artisan_email || "contact@artisanflow-ai.fr";
        const formattedAmount = formatEuros(invoice.amount_ttc_cents);

        const template = getInvoiceEmailTemplate({
          clientName: "Client",
          artisanName: artisanCompany,
          invoiceNumber: invoice.invoice_number || "Facture",
          amount: formattedAmount,
          step,
        });

        const resendRes = await fetch("https://api.resend.com/emails", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${RESEND_API_KEY}`,
          },
          body: JSON.stringify({
            from: `${artisanCompany} <relances@artisanflow-ai.fr>`,
            to: [invoice.client_email],
            reply_to: artisanEmail,
            subject: template.subject,
            html: template.html,
          }),
        });

        if (resendRes.ok) {
          await supabase.from("reminders").insert({
            tenant_id: invoice.tenant_id,
            reference_id: invoice.id,
            type: "invoice",
            step_key: `invoice_${step}`,
            sent_to: invoice.client_email,
            status: "sent",
          });
          sentResults.push({ type: "invoice", id: invoice.id, step });
        }
      }
    }

    return new Response(
      JSON.stringify({ success: true, count: sentResults.length, details: sentResults }),
      { headers: { ...corsHeaders, "Content-Type": "application/json" }, status: 200 }
    );
  } catch (err: any) {
    return new Response(
      JSON.stringify({ success: false, error: err.message }),
      { headers: { ...corsHeaders, "Content-Type": "application/json" }, status: 500 }
    );
  }
});