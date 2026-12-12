from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class RemediationAction(Base):
    __tablename__ = "remediation_actions"
    __table_args__ = (
        CheckConstraint(
            "approval_status IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_remediation_actions_approval_status",
        ),
        CheckConstraint(
            "execution_status IN ('NOT_EXECUTED', 'SUCCESS', 'FAILED')",
            name="ck_remediation_actions_execution_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("security_findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    proposed_action: Mapped[str] = mapped_column(String(255), nullable=False)
    action_details_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    approval_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="PENDING", index=True
    )
    approved_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    execution_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="NOT_EXECUTED", index=True
    )
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    execution_result: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    finding = relationship("SecurityFinding", back_populates="remediation_actions")
    approver = relationship("User", back_populates="approved_remediations")
