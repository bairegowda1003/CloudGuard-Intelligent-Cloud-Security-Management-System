from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ScanFindingEvent(Base):
    __tablename__ = "scan_finding_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('DETECTED_NEW', 'RE_DETECTED', 'RESOLVED')",
            name="ck_scan_finding_events_type",
        ),
        UniqueConstraint(
            "scan_run_id",
            "finding_id",
            name="uq_scan_finding_events_scan_finding",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scan_run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("scan_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    finding_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("security_findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    scan_run = relationship("ScanRun", back_populates="finding_events")
    finding = relationship("SecurityFinding", back_populates="scan_events")
