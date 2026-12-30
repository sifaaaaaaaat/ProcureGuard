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
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


if TYPE_CHECKING:
    from app.models.supplier import Supplier
    from app.models.goods_receipt import GoodsReceipt, GoodsReceiptLine
    from app.models.invoice import Invoice, InvoiceLine
    from app.models.import_batch import ImportBatch


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    __table_args__ = (
        UniqueConstraint(
            "supplier_id",
            "po_number",
            name="uq_purchase_orders_supplier_po_number",
        ),
        CheckConstraint(
            "status IN ('draft', 'approved', 'closed', 'cancelled')",
            name="ck_purchase_orders_status",
        ),
        CheckConstraint(
            "length(currency_code) = 3",
            name="ck_purchase_orders_currency_length",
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

    import_batch_id: Mapped[int | None] = mapped_column(
    Integer,
    ForeignKey(
        "import_batches.id",
        ondelete="RESTRICT",
    ),
    nullable=True,
    index=True,
    )

    po_number: Mapped[str] = mapped_column(
        String(60),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        server_default=text("'draft'"),
        nullable=False,
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        default="USD",
        server_default=text("'USD'"),
        nullable=False,
    )

    ordered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    expected_delivery_date: Mapped[date | None] = mapped_column(
        Date,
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
        back_populates="purchase_orders",
    )

    import_batch: Mapped["ImportBatch"] = relationship(
        "ImportBatch",
        back_populates="purchase_orders",
    )

    lines: Mapped[list[PurchaseOrderLine]] = relationship(
        "PurchaseOrderLine",
        back_populates="purchase_order",
    )

    goods_receipts: Mapped[list[GoodsReceipt]] = relationship(
        "GoodsReceipt",
        back_populates="purchase_order",
    )

    invoices: Mapped[list["Invoice"]] = relationship(
    "Invoice",
    back_populates="purchase_order",
    )

    def __repr__(self) -> str:
        return (
            f"<PurchaseOrder "
            f"id={self.id} "
            f"po_number={self.po_number!r} "
            f"status={self.status!r}>"
        )


class PurchaseOrderLine(Base):
    __tablename__ = "purchase_order_lines"

    __table_args__ = (
        UniqueConstraint(
            "purchase_order_id",
            "line_number",
            name="uq_purchase_order_lines_number",
        ),
        CheckConstraint(
            "line_number > 0",
            name="ck_purchase_order_lines_line_number",
        ),
        CheckConstraint(
            "ordered_quantity > 0",
            name="ck_purchase_order_lines_quantity",
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="ck_purchase_order_lines_unit_price",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    purchase_order_id: Mapped[int] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="RESTRICT"),
        nullable=False,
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

    ordered_quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        nullable=False,
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(18, 4),
        nullable=False,
    )

    purchase_order: Mapped[PurchaseOrder] = relationship(
        "PurchaseOrder",
        back_populates="lines",
    )
    goods_receipt_lines: Mapped[list[GoodsReceiptLine]] = relationship(
        "GoodsReceiptLine",
        back_populates="purchase_order_line",
    )

    invoice_lines: Mapped[list[InvoiceLine]] = relationship(
        "InvoiceLine",
        back_populates="purchase_order_line",
    )

    def __repr__(self) -> str:
        return (
            f"<PurchaseOrderLine "
            f"id={self.id} "
            f"item_code={self.item_code!r} "
            f"quantity={self.ordered_quantity}>"
        )