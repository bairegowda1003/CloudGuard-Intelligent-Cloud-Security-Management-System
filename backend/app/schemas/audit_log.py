from datetime import datetime
from typing import Any
from pydantic import BaseModel


class AuditLogOut(BaseModel):
    id: int
    user_id: int | None
    user_name: str
    user_email: str | None
    action: str
    entity_type: str
    entity_id: str
    description: str
    metadata: dict[str, Any]
    status: str
    created_at: datetime
