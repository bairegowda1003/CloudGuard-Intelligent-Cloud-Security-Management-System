from typing import Generic, TypeVar
from pydantic import BaseModel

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
    email: str
    password: str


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
