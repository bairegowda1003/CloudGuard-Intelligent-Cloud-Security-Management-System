from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def get_health(db: Session = Depends(get_db)) -> HealthResponse:
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        service="CloudGuard API",
        version=settings.VERSION,
        environment_mode=settings.ENVIRONMENT_MODE,
        cloud_connection=settings.CLOUD_CONNECTION_STATUS,
        database_connected=db_ok,
        phase="Phase 1 (Frontend + Database Foundation)",
    )
