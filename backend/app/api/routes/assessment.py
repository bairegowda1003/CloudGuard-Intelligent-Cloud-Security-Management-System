from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.engine.rules import get_all_rules
from app.schemas.assessment import (
    AssessmentRulesResponse,
    AssessmentSummaryOut,
    RuleCatalogueItemOut,
)
from app.services.assessment_service import get_assessment_summary

router = APIRouter(
    prefix="/assessment",
    tags=["Security Assessment Engine"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/rules", response_model=AssessmentRulesResponse)
def list_assessment_rules() -> AssessmentRulesResponse:
    """Return the registered simulated security assessment rule catalogue."""
    rules = get_all_rules()
    return AssessmentRulesResponse(
        environment_notice="LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION",
        total_rules=len(rules),
        rules=[
            RuleCatalogueItemOut(
                rule_id=r.rule_id,
                rule_name=r.rule_name,
                resource_category=r.resource_category,
                category=r.category,
                severity=r.severity,
                risk_score=r.risk_score,
                description=r.description,
                recommendation=r.recommendation,
                enabled=r.enabled,
            )
            for r in rules
        ],
    )


@router.get("/summary", response_model=AssessmentSummaryOut)
def read_assessment_summary(db: Session = Depends(get_db)) -> AssessmentSummaryOut:
    """Return telemetry from the latest simulated assessment run and ENGINE findings."""
    return AssessmentSummaryOut(**get_assessment_summary(db))
