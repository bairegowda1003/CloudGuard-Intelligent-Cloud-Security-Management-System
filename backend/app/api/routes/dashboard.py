from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.schemas.dashboard import DashboardAnalyticsResponse, DashboardSummaryResponse
from app.services.dashboard_service import get_dashboard_analytics, get_dashboard_summary

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/summary", response_model=DashboardSummaryResponse)
def read_dashboard_summary(db: Session = Depends(get_db)) -> DashboardSummaryResponse:
    return get_dashboard_summary(db)


@router.get("/analytics", response_model=DashboardAnalyticsResponse)
def read_dashboard_analytics(db: Session = Depends(get_db)) -> DashboardAnalyticsResponse:
    return get_dashboard_analytics(db)
