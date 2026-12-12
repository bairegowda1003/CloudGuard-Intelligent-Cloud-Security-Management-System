from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ScanRun(Base):
    __tablename__ = "scan_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cloud_account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cloud_accounts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scan_name: Mapped[str] = mapped_column(String(200), nullable=False)
    scan_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    scan_source: Mapped[str] = mapped_column(
        String(30), nullable=False, default="SEEDED", server_default="SEEDED", index=True
    )
    scan_status: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    total_resources: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_rules_evaluated: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    total_findings: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    critical_findings: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    high_findings: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    medium_findings: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    low_findings: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    new_findings_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    updated_findings_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    resolved_findings_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    not_assessed_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="{}", server_default="{}"
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    cloud_account = relationship("CloudAccount", back_populates="scan_runs")
    findings = relationship("SecurityFinding", back_populates="scan_run", cascade="all, delete-orphan")
    finding_events = relationship(
        "ScanFindingEvent", back_populates="scan_run", cascade="all, delete-orphan"
    )
    rule_results = relationship(
        "ScanRuleResult", back_populates="scan_run", cascade="all, delete-orphan"
    )
