export interface DashboardMetrics {
  financials: {
    total_invoiced_ttc: number;
    total_paid_ttc: number;
    total_due_ttc: number;
  };
  operational: {
    total_documents_processed: number;
    total_quotes: number;
    pending_reminders_to_approve: number;
    quality_alerts: number;
  };
}

export interface Invoice {
  id: string;
  invoice_number: string;
  client_name: string;
  issue_date: string;
  due_date: string;
  amount_ht: number;
  amount_ttc: number;
  amount_paid: number;
  amount_due: number;
  status: "provisoire" | "emise" | "envoyee" | "partiellement_payee" | "payee" | "en_retard" | "annulee";
}

export interface Quote {
  id: string;
  quote_number: string;
  client_name: string;
  issue_date: string;
  validity_date: string;
  amount_ht: number;
  amount_ttc: number;
  status: "brouillon" | "envoye" | "accepte" | "refuse" | "expire";
}

export interface Reminder {
  id: string;
  invoice_id: string;
  level: "R1" | "R2" | "R3";
  status: "brouillon" | "approuvee" | "envoyee" | "ignoree" | "annulee";
  subject: string;
  body: string;
  recipient_email: string;
  prepared_by_agent: boolean;
  sent_at?: string;
  created_at: string;
}

export interface ProcessDocumentResponse {
  status: string;
  document_id: string;
  filename?: string;
  quality_status: "passed" | "flagged" | "rejected";
  quality_details?: any;
  extracted_data?: {
    document_type: string;
    document_number: string;
    client_name: string;
    amount_ht: number;
    amount_tva: number;
    amount_ttc: number;
    tva_rate: number;
    extraction_method: string;
  };
  financial_entity_id?: string;
  due_date?: string;
  reminder_id?: string;
  reminder_status?: string;
}
