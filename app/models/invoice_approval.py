from sqlalchemy import Integer, ForeignKey, CheckConstraint, String, DateTime, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.models.approval_policy import ApprovalPolicy
    from app.models.invoice import Invoice
    from app.models.user import User

from app.db.base import Base


class InvoiceApproval(Base):
    __tablename__ = "invoice_approvals"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_invoice_approvals_status",
        ),
        UniqueConstraint(
            "invoice_id",
            name="uq_invoice_approvals_invoice_id",
        ),
        CheckConstraint(
            "("
            "status = 'pending' "
            "AND reviewer_id IS NULL "
            "AND decided_at IS NULL"
            ") OR ("
            "status IN ('approved', 'rejected') "
            "AND reviewer_id IS NOT NULL "
            "AND decided_at IS NOT NULL"
            ")",
            name="ck_invoice_approvals_decision_consistency",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )
    invoice_id: Mapped[int] = mapped_column(
        ForeignKey(
            "invoices.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        
    )

    approval_policy_id: Mapped[int] = mapped_column(
        ForeignKey(
            "approval_policies.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )
    reviewer_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending",
        nullable=False,
    )
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    invoice: Mapped["Invoice"] = relationship(
        "Invoice",
        back_populates="approval",
    )

    approval_policy: Mapped["ApprovalPolicy"] = relationship(
        "ApprovalPolicy",
        back_populates="invoice_approvals",
    )
    reviewer: Mapped["User | None"] = relationship(
        "User",
        back_populates="invoice_approvals",
    )





