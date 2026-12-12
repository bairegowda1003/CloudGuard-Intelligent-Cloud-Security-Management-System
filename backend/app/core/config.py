import secrets
from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATABASE_PATH = BASE_DIR / "cloudguard.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BASE_DIR / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "CloudGuard – Intelligent Cloud Security Management System"
    VERSION: str = "1.0.0-phase1"
    API_PREFIX: str = "/api"
    DATABASE_URL: str = f"sqlite:///{DATABASE_PATH.as_posix()}"
    ENVIRONMENT_MODE: str = "LOCAL_SIMULATION"
    CLOUD_CONNECTION_STATUS: str = "NOT_CONFIGURED"

    # Loaded from environment / backend/.env; ephemeral CSPRNG fallback prevents hardcoded secrets in source.
    JWT_SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    CORS_ORIGINS: list[str] = [
        "http://127.0.0.1:5180",
        "http://localhost:5180",
    ]
    CORS_ALLOW_METHODS: list[str] = ["GET", "POST", "OPTIONS"]
    CORS_ALLOW_HEADERS: list[str] = ["Content-Type", "Accept", "Authorization"]

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret_key(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) < 32 or stripped.startswith("replace-with-"):
            raise ValueError(
                "JWT_SECRET_KEY must be at least 32 characters and not a placeholder value."
            )
        return stripped


settings = Settings()
