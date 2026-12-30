from sqlalchemy import Integer, Text, String, UniqueConstraint, CheckConstraint, Numeric, Boolean, true, DateTime, func
from decimal import Decimal
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.models.invoice_approval import InvoiceApproval

from app.db.base import Base


class ApprovalPolicy(Base):
    __tablename__ = "approval_policies"

    __table_args__ = (UniqueConstraint(
        "name",
        name="uq_approval_policies_name"
    ),
    CheckConstraint(
        "threshold_amount >= 0",
        name="ck_approval_policies_threshold_amount",
    ),
    CheckConstraint(
        "length(currency_code) = 3",
        name="ck_approval_policies_currency_code_length",
    ),
    CheckConstraint(
        "required_role IN ("
        "'department_manager', "
        "'finance_manager', "
        "'senior_finance'"")",
        name="ck_approval_policies_required_role",
    ),
    UniqueConstraint(
    "currency_code",
    "threshold_amount",
    name="uq_approval_policies_currency_threshold",
    ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    threshold_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
    )

    required_role: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=true(),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    invoice_approvals: Mapped[list["InvoiceApproval"]] = relationship(
        "InvoiceApproval",
        back_populates="approval_policy",
    )