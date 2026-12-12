from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class CloudAccount(Base):
    __tablename__ = "cloud_accounts"
    __table_args__ = (
        CheckConstraint(
            "provider IN ('LOCAL_SIMULATION', 'AWS')",
            name="ck_cloud_accounts_provider",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_name: Mapped[str] = mapped_column(String(150), nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default="LOCAL_SIMULATION", index=True)
    account_identifier: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    environment_type: Mapped[str] = mapped_column(String(50), nullable=False, default="DEMONSTRATION")
    connection_status: Mapped[str] = mapped_column(String(50), nullable=False, default="NOT_CONFIGURED")
    region: Mapped[str] = mapped_column(String(64), nullable=False, default="us-east-1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    resources = relationship("CloudResource", back_populates="cloud_account", cascade="all, delete-orphan")
    scan_runs = relationship("ScanRun", back_populates="cloud_account", cascade="all, delete-orphan")
