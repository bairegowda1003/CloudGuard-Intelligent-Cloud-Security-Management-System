from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATABASE_PATH = BASE_DIR / "cloudguard.db"


class Settings(BaseSettings):
    PROJECT_NAME: str = "CloudGuard – Intelligent Cloud Security Management System"
    VERSION: str = "1.0.0-phase1"
    API_PREFIX: str = "/api"
    DATABASE_URL: str = f"sqlite:///{DATABASE_PATH.as_posix()}"
    ENVIRONMENT_MODE: str = "LOCAL_SIMULATION"
    CLOUD_CONNECTION_STATUS: str = "NOT_CONFIGURED"
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


settings = Settings()
