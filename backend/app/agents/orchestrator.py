import logging
import uuid
from decimal import Decimal
from datetime import datetime, timezone
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session

from app.agents.document_agent import run_document_agent
from app.agents.finance_agent import run_finance_agent
from app.agents.followup_agent import run_followup_agent
from app.models import Extraction, QualityCheck, AuditLog, Document, AgentName, AuditActionType, QualityResult

logger = logging.getLogger(__name__)

def document_agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    doc_id = state.get("document_id")
    tenant_id = state.get("tenant_id")
    logger.info(f"--- [1/4] Document Agent pour document {doc_id} ---")
    
    text = state.get("text_content") or state.get("raw_text") or state.get("text") or ""
    extracted = run_document_agent(text)
    state["extracted_data"] = extracted
    
    db: Session = state["db"]
    ht = float(extracted.get("amount_ht", 0.0))
    tva = float(extracted.get("amount_tva", 0.0))
    ttc = float(extracted.get("amount_ttc", 0.0))
    tva_rate = float(extracted.get("tva_rate", 20.0))
    confidence = int(float(extracted.get("confidence", 0.8)) * 100)
    
    extraction_record = Extraction(
        tenant_id=uuid.UUID(str(tenant_id)),
        document_id=uuid.UUID(str(doc_id)),
        document_number=str(extracted.get("document_number", ""))[:50],
        amount_ht_cents=int(round(ht * 100)),
        vat_amount_cents=int(round(tva * 100)),
        amount_ttc_cents=int(round(ttc * 100)),
        vat_rate=Decimal(str(tva_rate)),
        confidence_score=confidence,
        raw_json=extracted
    )
    db.add(extraction_record)
    db.commit()
    db.refresh(extraction_record)
    
    state["extraction_id"] = str(extraction_record.id)
    return state

def quality_agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("--- [2/4] Quality Agent pour validation des règles métier ---")
    data = state.get("extracted_data", {})
    
    ht = float(data.get("amount_ht", 0.0))
    tva = float(data.get("amount_tva", 0.0))
    ttc = float(data.get("amount_ttc", 0.0))
    tva_rate = float(data.get("tva_rate", 20.0))
    
    math_valid = abs((ht + tva) - ttc) <= 0.02
    valid_rates = [20.0, 10.0, 5.5, 2.1, 0.0]
    rate_valid = tva_rate in valid_rates
    
    is_passed = math_valid and rate_valid
    details = {
        "math_check_ht_tva_ttc": math_valid,
        "tva_rate_valid": rate_valid,
        "calculated_ttc": round(ht + tva, 2),
        "provided_ttc": ttc
    }
    
    db: Session = state["db"]
    tenant_id = uuid.UUID(str(state.get("tenant_id")))
    doc_id = uuid.UUID(str(state.get("document_id")))
    ext_id = uuid.UUID(str(state.get("extraction_id")))
    
    qc_record = QualityCheck(
        tenant_id=tenant_id,
        extraction_id=ext_id,
        check_type="coherence_financiere",
        result=QualityResult.passed if is_passed else QualityResult.flagged,
        details=details,
        anomaly_description=None if is_passed else "Incohérence montants ou taux TVA invalide"
    )
    db.add(qc_record)
    
    audit_record = AuditLog(
        tenant_id=tenant_id,
        agent_name=AgentName.quality,
        action_type=AuditActionType.validate,
        entity_type="document",
        entity_id=doc_id,
        data_after={"is_passed": is_passed, "details": details}
    )
    db.add(audit_record)
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if doc:
        if is_passed:
            doc.processed_at = datetime.now(timezone.utc)
            doc.confidence_score = int(float(data.get("confidence", 0.8)) * 100)
        db.add(doc)
        
    db.commit()
    
    state["quality_checks"] = details
    state["is_passed"] = is_passed
    state["status"] = "completed" if is_passed else "flagged"
    return state

def finance_agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if not state.get("is_passed", False):
        logger.warning("Document FLAGGED: Finance Agent ignoré.")
        return state
    logger.info("--- [3/4] Finance Agent pour création Facture/Devis ---")
    return run_finance_agent(state)

def followup_agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if not state.get("is_passed", False):
        logger.warning("Document FLAGGED: Follow-up Agent ignoré.")
        return state
    logger.info("--- [4/4] Follow-up Agent pour préparation du brouillon de relance ---")
    return run_followup_agent(state)

workflow = StateGraph(Dict[str, Any])
workflow.add_node("document_agent", document_agent_node)
workflow.add_node("quality_agent", quality_agent_node)
workflow.add_node("finance_agent", finance_agent_node)
workflow.add_node("followup_agent", followup_agent_node)

workflow.set_entry_point("document_agent")
workflow.add_edge("document_agent", "quality_agent")
workflow.add_edge("quality_agent", "finance_agent")
workflow.add_edge("finance_agent", "followup_agent")
workflow.add_edge("followup_agent", END)

orchestrator_graph = workflow.compile()
orchestrator_app = orchestrator_graph
