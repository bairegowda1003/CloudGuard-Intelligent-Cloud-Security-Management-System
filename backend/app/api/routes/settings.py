from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models import ApplicationSetting, CloudAccount
from app.schemas.setting import ApplicationSettingOut, SettingsOverviewResponse

router = APIRouter(
    prefix="/settings",
    tags=["Settings"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=SettingsOverviewResponse)
def get_settings(db: Session = Depends(get_db)) -> SettingsOverviewResponse:
    db_status = "Connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "Error"

    accounts = db.query(CloudAccount).order_by(CloudAccount.id.asc()).all()
    app_settings = db.query(ApplicationSetting).order_by(ApplicationSetting.setting_key.asc()).all()

    return SettingsOverviewResponse(
        environment_mode=settings.ENVIRONMENT_MODE,
        cloud_connection_status=settings.CLOUD_CONNECTION_STATUS,
        database_engine="SQLite (SQLAlchemy ORM + Alembic)",
        database_status=db_status,
        phase="Phase 1 – Frontend, Navigation & Database Foundation",
        cloud_accounts=[
            {
                "id": a.id,
                "account_name": a.account_name,
                "provider": a.provider,
                "account_identifier": a.account_identifier,
                "environment_type": a.environment_type,
                "connection_status": a.connection_status,
                "region": a.region,
            }
            for a in accounts
        ],
        settings=[
            ApplicationSettingOut(
                id=s.id,
                setting_key=s.setting_key,
                setting_value=s.setting_value,
                updated_at=s.updated_at,
            )
            for s in app_settings
        ],
    )
