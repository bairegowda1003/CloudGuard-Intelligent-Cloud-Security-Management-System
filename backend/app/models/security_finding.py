from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class SecurityFinding(Base):
    __tablename__ = "security_findings"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW')",
            name="ck_security_findings_severity",
        ),
        CheckConstraint(
            "status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'ACCEPTED_RISK')",
            name="ck_security_findings_status",
        ),
        CheckConstraint(
            "source IN ('SEEDED', 'ENGINE')",
            name="ck_security_findings_source",
        ),
        CheckConstraint(
            "priority IN ('P1', 'P2', 'P3', 'P4')",
            name="ck_security_findings_priority",
        ),
        Index(
            "uq_security_findings_engine_resource_rule",
            "resource_id",
            "rule_id",
            unique=True,
            sqlite_where=text("source = 'ENGINE' AND rule_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scan_run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("scan_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resource_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cloud_resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    finding_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    source: Mapped[str] = mapped_column(
        String(20), nullable=False, default="SEEDED", server_default="SEEDED", index=True
    )
    rule_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    priority: Mapped[str] = mapped_column(
        String(10), nullable=False, default="P3", server_default="P3", index=True
    )
    priority_rank: Mapped[int] = mapped_column(
        Integer, nullable=False, default=3, server_default="3", index=True
    )
    risk_factors_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="{}", server_default="{}"
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="OPEN", index=True)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    last_detected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    scan_run = relationship("ScanRun", back_populates="findings")
    resource = relationship("CloudResource", back_populates="findings")
    remediation_actions = relationship(
        "RemediationAction", back_populates="finding", cascade="all, delete-orphan"
    )
    scan_events = relationship(
        "ScanFindingEvent", back_populates="finding", cascade="all, delete-orphan"
    )
