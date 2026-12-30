from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


if TYPE_CHECKING:
    from app.models.invoice import Invoice, InvoiceLine
    from app.models.review_action import ReviewAction


class InvoiceException(Base):
    __tablename__ = "invoice_exceptions"

    __table_args__ = (
        UniqueConstraint(
            "invoice_id",
            "fingerprint",
            name="uq_invoice_exceptions_fingerprint",
        ),
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_invoice_exceptions_severity",
        ),
        CheckConstraint(
            "status IN ('open', 'in_review', 'waiting_for_information', "
            "'resolved', 'waived', 'dismissed')",
            name="ck_invoice_exceptions_status",
        ),
        CheckConstraint(
            "currency_code IS NULL OR length(currency_code) = 3",
            name="ck_invoice_exceptions_currency_length",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    invoice_id: Mapped[int] = mapped_column(
        ForeignKey("invoices.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    invoice_line_id: Mapped[int | None] = mapped_column(
        ForeignKey("invoice_lines.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    rule_code: Mapped[str] = mapped_column(
        String(60),
        nullable=False,
    )

    fingerprint: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        default="medium",
        server_default=text("'medium'"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="open",
        server_default=text("'open'"),
        nullable=False,
    )

    expected_quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 3),
        nullable=True,
    )

    actual_quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 3),
        nullable=True,
    )

    expected_unit_price: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 4),
        nullable=True,
    )

    actual_unit_price: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 4),
        nullable=True,
    )

    variance_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2),
        nullable=True,
    )

    currency_code: Mapped[str | None] = mapped_column(
        String(3),
        nullable=True,
    )

    evidence: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        server_default=text("'{}'::jsonb"),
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

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    invoice: Mapped[Invoice] = relationship(
        "Invoice",
        back_populates="exceptions",
    )

    invoice_line: Mapped[InvoiceLine | None] = relationship(
        "InvoiceLine",
        back_populates="exceptions",
    )

    def __repr__(self) -> str:
        return (
            f"<InvoiceException "
            f"id={self.id} "
            f"rule_code={self.rule_code!r} "
            f"severity={self.severity!r} "
            f"status={self.status!r}>"
        )

    review_actions: Mapped[list["ReviewAction"]] = relationship(
        "ReviewAction",
        back_populates="exception",
    )