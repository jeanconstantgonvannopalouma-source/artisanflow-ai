from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.agents.orchestrator import orchestrator_app

router = APIRouter()


class DocumentPipelineRequest(BaseModel):
    tenant_id: str
    text_content: str


@router.post("/run-pipeline")
def run_document_pipeline(request: DocumentPipelineRequest):
    """
    Déclenche le workflow multi-agents LangGraph:
    CEO Agent -> Document Agent (extraction) -> Quality Agent (vérification)
    """
    initial_state = {
        "tenant_id": request.tenant_id,
        "document_text": request.text_content,
        "extracted_data": None,
        "quality_report": None,
        "status": "pending",
        "error": None,
    }

    final_state = orchestrator_app.invoke(initial_state)

    if final_state["status"] == "failed":
        import logging
        logging.getLogger("artisanflow.agent").error(f"Pipeline failed: {final_state['error']}")
        raise HTTPException(status_code=500, detail="Une erreur interne est survenue lors du traitement du document.")

    return {
        "status": final_state["status"],
        "extracted_data": final_state["extracted_data"],
        "quality_report": final_state["quality_report"],
    }