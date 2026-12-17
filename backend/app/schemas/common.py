from typing import Generic, TypeVar
from pydantic import BaseModel, Field, field_validator

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment_mode: str
    cloud_connection: str
    database_connected: bool
    phase: str


class DemoLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, value: str) -> str:
        trimmed = value.strip()
        if len(trimmed) < 3 or "@" not in trimmed:
            raise ValueError("A valid demonstration email address is required.")
        return trimmed

    @field_validator("password")
    @classmethod
    def validate_password_not_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Password must not be empty.")
        return value


class DemoUserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    environment_mode: str
    is_demo: bool = True


class AuthLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: DemoUserOut


class LogoutResponse(BaseModel):
    detail: str
