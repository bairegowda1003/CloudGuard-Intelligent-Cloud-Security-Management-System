import secrets
from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATABASE_PATH = BASE_DIR / "cloudguard.db"

SUPPORTED_JWT_ALGORITHMS = frozenset({"HS256", "HS384", "HS512"})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BASE_DIR / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "CloudGuard – Intelligent Cloud Security Management System"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    DATABASE_URL: str = f"sqlite:///{DATABASE_PATH.as_posix()}"
    ENVIRONMENT_MODE: str = "LOCAL_SIMULATION"
    CLOUD_CONNECTION_STATUS: str = "NOT_CONFIGURED"
    ENABLE_API_DOCS: bool = True

    # Loaded from environment / backend/.env; ephemeral CSPRNG fallback prevents hardcoded secrets in source.
    JWT_SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # P8.3.3 local authentication hardening settings (single-process simulation defaults).
    AUTH_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60
    AUTH_MAX_REQUEST_BODY_BYTES: int = 16384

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

    @field_validator("JWT_ALGORITHM")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        normalized = value.strip().upper()
        if normalized not in SUPPORTED_JWT_ALGORITHMS:
            raise ValueError(
                f"Unsupported JWT_ALGORITHM '{value}'. Allowed algorithms: {', '.join(sorted(SUPPORTED_JWT_ALGORITHMS))}."
            )
        return normalized

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def validate_access_token_expiry(cls, value: int) -> int:
        if value < 1 or value > 1440:
            raise ValueError(
                "ACCESS_TOKEN_EXPIRE_MINUTES must be between 1 and 1440 minutes."
            )
        return value

    @field_validator("AUTH_RATE_LIMIT_MAX_ATTEMPTS")
    @classmethod
    def validate_rate_limit_max_attempts(cls, value: int) -> int:
        if value < 1 or value > 1000:
            raise ValueError("AUTH_RATE_LIMIT_MAX_ATTEMPTS must be between 1 and 1000.")
        return value

    @field_validator("AUTH_RATE_LIMIT_WINDOW_SECONDS")
    @classmethod
    def validate_rate_limit_window(cls, value: int) -> int:
        if value < 1 or value > 3600:
            raise ValueError("AUTH_RATE_LIMIT_WINDOW_SECONDS must be between 1 and 3600.")
        return value

    @field_validator("AUTH_MAX_REQUEST_BODY_BYTES")
    @classmethod
    def validate_auth_max_body_bytes(cls, value: int) -> int:
        if value < 512 or value > 1_048_576:
            raise ValueError("AUTH_MAX_REQUEST_BODY_BYTES must be between 512 and 1048576 bytes.")
        return value


settings = Settings()
