from datetime import datetime, timezone
import json
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models import ApplicationSetting, AuditLog, CloudAccount, User
from app.schemas.setting import (
    ApplicationSettingOut,
    SettingsOverviewResponse,
    UserPreferencesOut,
    UserPreferencesUpdate,
)

router = APIRouter(
    prefix="/settings",
    tags=["Settings"],
    dependencies=[Depends(get_current_user)],
)


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in ("true", "1", "yes", "on")


def _extract_preferences(app_settings: list[ApplicationSetting]) -> UserPreferencesOut:
    by_key = {s.setting_key: s.setting_value for s in app_settings}
    badges_raw = by_key.get("display_simulation_badges", by_key.get("demo_banner_visible"))
    compact_raw = by_key.get("compact_table_density")
    return UserPreferencesOut(
        display_simulation_badges=_parse_bool(badges_raw, True),
        compact_table_density=_parse_bool(compact_raw, False),
    )


def _upsert_setting(db: Session, key: str, value: str, now: datetime) -> None:
    record = (
        db.query(ApplicationSetting)
        .filter(ApplicationSetting.setting_key == key)
        .first()
    )
    if record:
        record.setting_value = value
        record.updated_at = now
    else:
        db.add(
            ApplicationSetting(
                setting_key=key,
                setting_value=value,
                updated_at=now,
            )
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
        preferences=_extract_preferences(app_settings),
    )


@router.post("/preferences", response_model=UserPreferencesOut)
def update_preferences(
    payload: UserPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferencesOut:
    """Persist workspace display preferences in application_settings and record an audit event."""
    now = datetime.now(timezone.utc)
    badges_val = "true" if payload.display_simulation_badges else "false"
    compact_val = "true" if payload.compact_table_density else "false"

    _upsert_setting(db, "display_simulation_badges", badges_val, now)
    _upsert_setting(db, "demo_banner_visible", badges_val, now)
    _upsert_setting(db, "compact_table_density", compact_val, now)

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="SETTINGS_PREFERENCES_UPDATED",
            entity_type="SYSTEM",
            entity_id="application_settings",
            description=(
                f"Updated UI preferences: display_simulation_badges={badges_val}, "
                f"compact_table_density={compact_val}."
            ),
            metadata_json=json.dumps(
                {
                    "status": "SUCCESS",
                    "display_simulation_badges": payload.display_simulation_badges,
                    "compact_table_density": payload.compact_table_density,
                }
            ),
            created_at=now,
        )
    )
    db.commit()

    return UserPreferencesOut(
        display_simulation_badges=payload.display_simulation_badges,
        compact_table_density=payload.compact_table_density,
    )
