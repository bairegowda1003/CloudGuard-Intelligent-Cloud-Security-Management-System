from datetime import datetime
from pydantic import BaseModel


class ApplicationSettingOut(BaseModel):
    id: int
    setting_key: str
    setting_value: str
    updated_at: datetime


class SettingsOverviewResponse(BaseModel):
    environment_mode: str
    cloud_connection_status: str
    database_engine: str
    database_status: str
    phase: str
    cloud_accounts: list[dict]
    settings: list[ApplicationSettingOut]
