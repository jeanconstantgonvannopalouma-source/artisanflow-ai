from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional, Dict, Any
from app.models import (
    AgentMission, AuditLog, QualityCheck,
    AgentName, MissionStatus, AuditActionType, QualityResult
)


class AuditService:
    """Service d'audit et de suivi des opérations agents."""

    @staticmethod
    def create_mission(
        db: Session,
        tenant_id: UUID,
        source_agent: AgentName,
        target_agent: AgentName,
        objective: str,
        input_data: Optional[Dict[str, Any]] = None,
        parent_mission_id: Optional[UUID] = None
    ) -> AgentMission:
        mission = AgentMission(
            tenant_id=tenant_id,
            source_agent=source_agent,
            target_agent=target_agent,
            objective=objective,
            input_data=input_data,
            parent_mission_id=parent_mission_id,
            status=MissionStatus.en_cours
        )
        db.add(mission)
        db.commit()
        db.refresh(mission)
        return mission

    @staticmethod
    def complete_mission(
        db: Session,
        mission_id: UUID,
        output_data: Dict[str, Any],
        estimated_cost_cents: int = 1
    ):
        mission = db.query(AgentMission).filter(AgentMission.id == mission_id).first()
        if mission:
            mission.status = MissionStatus.terminee
            mission.output_data = output_data
            mission.estimated_cost_cents = estimated_cost_cents
            db.commit()

    @staticmethod
    def fail_mission(db: Session, mission_id: UUID, error_message: str):
        mission = db.query(AgentMission).filter(AgentMission.id == mission_id).first()
        if mission:
            mission.status = MissionStatus.echouee
            mission.error_message = error_message
            db.commit()

    @staticmethod
    def log_quality_check(
        db: Session,
        tenant_id: UUID,
        mission_id: UUID,
        extraction_id: UUID,
        result: QualityResult,
        details: Dict[str, Any],
        anomaly_description: Optional[str] = None
    ) -> QualityCheck:
        check = QualityCheck(
            tenant_id=tenant_id,
            mission_id=mission_id,
            extraction_id=extraction_id,
            check_type="extraction_verification",
            result=result,
            details=details,
            anomaly_description=anomaly_description
        )
        db.add(check)
        db.commit()
        db.refresh(check)
        return check

    @staticmethod
    def log_action(
        db: Session,
        tenant_id: UUID,
        action_type: AuditActionType,
        entity_type: str,
        entity_id: UUID,
        agent_name: Optional[AgentName] = None,
        user_id: Optional[UUID] = None,
        data_after: Optional[Dict[str, Any]] = None
    ):
        log = AuditLog(
            tenant_id=tenant_id,
            user_id=user_id,
            agent_name=agent_name,
            action_type=action_type,
            entity_type=entity_type,
            entity_id=entity_id,
            data_after=data_after
        )
        db.add(log)
        db.commit()