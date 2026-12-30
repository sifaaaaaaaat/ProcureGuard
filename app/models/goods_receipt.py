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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


if TYPE_CHECKING:
    from app.models.purchase_order import PurchaseOrder, PurchaseOrderLine
    from app.models.import_batch import ImportBatch


class GoodsReceipt(Base):
    __tablename__ = "goods_receipts"

    __table_args__ = (
        UniqueConstraint(
            "purchase_order_id",
            "receipt_number",
            name="uq_goods_receipts_po_receipt_number",
        ),
        CheckConstraint(
            "status IN ('draft', 'posted', 'cancelled')",
            name="ck_goods_receipts_status",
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

    import_batch_id: Mapped[int | None] = mapped_column(
    Integer,
    ForeignKey(
        "import_batches.id",
        ondelete="RESTRICT",
    ),
    nullable=True,
    index=True,
    )

    receipt_number: Mapped[str] = mapped_column(
        String(60),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        server_default=text("'draft'"),
        nullable=False,
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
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

    purchase_order: Mapped[PurchaseOrder] = relationship(
        "PurchaseOrder",
        back_populates="goods_receipts",
    )

    import_batch: Mapped["ImportBatch"] = relationship(
        "ImportBatch",
        back_populates="goods_receipts",
    )

    lines: Mapped[list[GoodsReceiptLine]] = relationship(
        "GoodsReceiptLine",
        back_populates="goods_receipt",
    )

    def __repr__(self) -> str:
        return (
            f"<GoodsReceipt "
            f"id={self.id} "
            f"receipt_number={self.receipt_number!r} "
            f"status={self.status!r}>"
        )


class GoodsReceiptLine(Base):
    __tablename__ = "goods_receipt_lines"

    __table_args__ = (
        UniqueConstraint(
            "goods_receipt_id",
            "line_number",
            name="uq_goods_receipt_lines_number",
        ),
        CheckConstraint(
            "line_number > 0",
            name="ck_goods_receipt_lines_number",
        ),
        CheckConstraint(
            "quantity_received > 0",
            name="ck_goods_receipt_lines_received",
        ),
        CheckConstraint(
            "quantity_accepted >= 0",
            name="ck_goods_receipt_lines_accepted",
        ),
        CheckConstraint(
            "quantity_rejected >= 0",
            name="ck_goods_receipt_lines_rejected",
        ),
        CheckConstraint(
            "quantity_accepted + quantity_rejected <= quantity_received",
            name="ck_goods_receipt_lines_quantity_balance",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    goods_receipt_id: Mapped[int] = mapped_column(
        ForeignKey("goods_receipts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    purchase_order_line_id: Mapped[int] = mapped_column(
        ForeignKey("purchase_order_lines.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    line_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    quantity_received: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        nullable=False,
    )

    quantity_accepted: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        default=Decimal("0"),
        server_default=text("0"),
        nullable=False,
    )

    quantity_rejected: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        default=Decimal("0"),
        server_default=text("0"),
        nullable=False,
    )

    goods_receipt: Mapped[GoodsReceipt] = relationship(
        "GoodsReceipt",
        back_populates="lines",
    )

    purchase_order_line: Mapped[PurchaseOrderLine] = relationship(
        "PurchaseOrderLine",
        back_populates="goods_receipt_lines",
    )

    @property
    def quantity_pending_inspection(self) -> Decimal:
        return (
            self.quantity_received
            - self.quantity_accepted
            - self.quantity_rejected
        )

    def __repr__(self) -> str:
        return (
            f"<GoodsReceiptLine "
            f"id={self.id} "
            f"received={self.quantity_received} "
            f"accepted={self.quantity_accepted}>"
        )