from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class CloudResource(Base):
    __tablename__ = "cloud_resources"
    __table_args__ = (
        CheckConstraint(
            "resource_type IN ('S3_BUCKET', 'IAM_USER', 'IAM_POLICY', 'EC2_INSTANCE', 'SECURITY_GROUP')",
            name="ck_cloud_resources_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cloud_account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cloud_accounts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resource_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    resource_identifier: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    region: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    environment: Mapped[str] = mapped_column(String(50), nullable=False, default="Simulation", index=True)
    configuration_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    security_status: Mapped[str] = mapped_column(String(40), nullable=False, default="SECURE", index=True)
    risk_score: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0, server_default="0.0", index=True
    )
    risk_factors_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="{}", server_default="{}"
    )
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

    cloud_account = relationship("CloudAccount", back_populates="resources")
    findings = relationship("SecurityFinding", back_populates="resource", cascade="all, delete-orphan")
    rule_results = relationship("ScanRuleResult", back_populates="resource", cascade="all, delete-orphan")
