from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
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
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.invoice_approval import InvoiceApproval
from app.db.base import Base


if TYPE_CHECKING:
    from app.models.supplier import Supplier
    from app.models.purchase_order import PurchaseOrder, PurchaseOrderLine
    from app.models.invoice_exception import InvoiceException
    from app.models.import_batch import ImportBatch


class Invoice(Base):
    __tablename__ = "invoices"

    __table_args__ = (
        UniqueConstraint(
            "supplier_id",
            "normalized_invoice_number",
            name="uq_invoices_supplier_normalized_number",
        ),
        CheckConstraint(
            "status IN ('draft', 'submitted', 'on_hold', 'approved', 'rejected', 'paid')",
            name="ck_invoices_status",
        ),
        CheckConstraint(
            "length(currency_code) = 3",
            name="ck_invoices_currency_length",
        ),
        CheckConstraint(
            "subtotal >= 0",
            name="ck_invoices_subtotal",
        ),
        CheckConstraint(
            "tax_amount >= 0",
            name="ck_invoices_tax_amount",
        ),
        CheckConstraint(
            "shipping_amount >= 0",
            name="ck_invoices_shipping_amount",
        ),
        CheckConstraint(
            "total_amount >= 0",
            name="ck_invoices_total_amount",
        ),
        CheckConstraint(
            "total_amount = subtotal + tax_amount + shipping_amount",
            name="ck_invoices_total_calculation",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    purchase_order_id: Mapped[int] = mapped_column(
    ForeignKey("purchase_orders.id", ondelete="RESTRICT"),
    nullable=False,
    index=True,
    )

    import_batch_id: Mapped[int | None] = mapped_column(
    Integer,
    ForeignKey(
        "import_batches.id",
        ondelete="RESTRICT",
    ),
    nullable=True,
    index=True,
    )

    invoice_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    normalized_invoice_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        server_default=text("'draft'"),
        nullable=False,
    )

    invoice_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    due_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        default=Decimal("0.00"),
        server_default=text("0"),
        nullable=False,
    )

    shipping_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        default=Decimal("0.00"),
        server_default=text("0"),
        nullable=False,
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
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

    
    supplier: Mapped[Supplier] = relationship(
        "Supplier",
        back_populates="invoices",
    )

    purchase_order: Mapped[PurchaseOrder] = relationship(
    "PurchaseOrder",
    back_populates="invoices",
    )
    
    import_batch: Mapped["ImportBatch | None"] = relationship(
    "ImportBatch",
    back_populates="invoices",
    )
   
    lines: Mapped[list[InvoiceLine]] = relationship(
        "InvoiceLine",
        back_populates="invoice",
    )

    
    exceptions: Mapped[list[InvoiceException]] = relationship(
        "InvoiceException",
        back_populates="invoice",
    )

    def __repr__(self) -> str:
        return (
            f"<Invoice "
            f"id={self.id} "
            f"invoice_number={self.invoice_number!r} "
            f"status={self.status!r}>"
        )

    approval: Mapped["InvoiceApproval | None"] = relationship(
        "InvoiceApproval",
        back_populates="invoice",
    )


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"

    __table_args__ = (
        UniqueConstraint(
            "invoice_id",
            "line_number",
            name="uq_invoice_lines_number",
        ),
        CheckConstraint(
            "line_number > 0",
            name="ck_invoice_lines_number",
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_invoice_lines_quantity",
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="ck_invoice_lines_unit_price",
        ),
        CheckConstraint(
            "line_total >= 0",
            name="ck_invoice_lines_total",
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

    purchase_order_line_id: Mapped[int | None] = mapped_column(
        ForeignKey("purchase_order_lines.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    line_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    item_code: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        nullable=False,
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(18, 4),
        nullable=False,
    )

    line_total: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    
    invoice: Mapped[Invoice] = relationship(
        "Invoice",
        back_populates="lines",
    )

    purchase_order_line: Mapped[PurchaseOrderLine | None] = relationship(
        "PurchaseOrderLine",
        back_populates="invoice_lines",
    )

    exceptions: Mapped[list[InvoiceException]] = relationship(
        "InvoiceException",
        back_populates="invoice_line",
    )

    def __repr__(self) -> str:
        return (
            f"<InvoiceLine "
            f"id={self.id} "
            f"item_code={self.item_code!r} "
            f"quantity={self.quantity}>"
        )