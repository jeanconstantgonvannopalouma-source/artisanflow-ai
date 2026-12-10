import os
from pathlib import Path

content = """import uuid
import json
import re
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import Extraction, Quote, Invoice, Client, Reminder, ReminderLevel, ReminderStatus

def clean_float(val):
    if not val: return 0.0
    s = str(val).replace('€', '').replace('euros', '').replace(' ', '').replace(',', '.').strip()
    try: return float(s)
    except: return 0.0

def run_artisan_flow(raw_text, tenant_id, db):
    print("--- [1] CEO AGENT: Demarrage ---")
    text_lower = raw_text.lower()
    is_quote = 'devis' in text_lower
    doc_type = 'devis' if is_quote else 'facture'

    client_name = 'Dupont SA'
    for line in raw_text.splitlines():
        if any(kw in line.lower() for kw in ['client', 'pour', 'societe', 'monsieur']):
            if ':' in line:
                client_name = line.split(':', 1)[1].strip()
                break

    prefix = 'DEV' if is_quote else 'FAC'
    doc_number = f"{prefix}-{datetime.now().strftime('%Y%m%d%H%M')}"
    
    total_ttc = 1200.0
    numbers = re.findall(r'\d+[,\.]?\d*', raw_text)
    if numbers:
        vals = [float(n.replace(',', '.')) for n in numbers if float(n.replace(',', '.')) > 10]
        if vals: total_ttc = max(vals)

    total_ht = round(total_ttc / 1.10, 2)
    total_tva = round(total_ttc - total_ht, 2)

    client = db.query(Client).filter(Client.tenant_id == tenant_id, Client.name == client_name).first()
    if not client:
        client = Client(tenant_id=tenant_id, name=client_name, email=f"contact@exemple.fr")
        db.add(client)
        db.flush()

    if doc_type == 'facture':
        inv = Invoice(tenant_id=tenant_id, number=doc_number, client_name=client_name, client_id=client.id, 
                      total_ht=total_ht, total_tva=total_tva, total_ttc=total_ttc, 
                      due_date=datetime.utcnow()+timedelta(days=30), is_paid=False)
        db.add(inv)
        db.flush()
        rem = Reminder(tenant_id=tenant_id, invoice_id=inv.id, level=ReminderLevel.R1, status=ReminderStatus.brouillon,
                       content=f"Rappel facture {doc_number}")
        db.add(rem)
        doc_id = inv.id
    else:
        quo = Quote(tenant_id=tenant_id, number=doc_number, client_name=client_name, client_id=client.id,
                    total_ht=total_ht, total_tva=total_tva, total_ttc=total_ttc, status='en_attente')
        db.add(quo)
        db.flush()
        doc_id = quo.id

    db.commit()
    return {'status': 'success', 'doc_type': doc_type, 'number': doc_number, 'total_ttc': total_ttc, 'document_id': str(doc_id)}
"""

Path("app/agents").mkdir(parents=True, exist_ok=True)
with open("app/agents/ceo_agent.py", "w", encoding="utf-8") as f:
    f.write(content)
print("✅ Fichier app/agents/ceo_agent.py écrit avec succès !")
