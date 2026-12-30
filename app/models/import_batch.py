from sqlalchemy import Integer, ForeignKey, CheckConstraint, String, DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime

from app.db.base import Base
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.models.purchase_order import PurchaseOrder
    from app.models.goods_receipt import GoodsReceipt
    from app.models.invoice import Invoice
    from app.models.user import User
    from app.models.import_batch_error import ImportBatchError

class ImportBatch(Base):
    __tablename__ = "import_batches"

    __table_args__ = (
        CheckConstraint(
            "import_type IN ("
            "'purchase_orders', "
            "'goods_receipts', "
            "'invoices'"
            ")",
            name="ck_import_batches_import_type",
        ),
        CheckConstraint(
            "status IN ("
            "'pending', "
            "'processing', "
            "'completed', "
            "'completed_with_errors', "
            "'failed'"
            ")",
            name="ck_import_batches_status",
        ),
        CheckConstraint(
            "total_rows >= 0",
            name="ck_import_batches_total_rows",
        ),
        CheckConstraint(
            "successful_rows >= 0",
            name="ck_import_batches_successful_rows",
        ),
        CheckConstraint(
            "failed_rows >= 0",
            name="ck_import_batches_failed_rows",
        ),
        CheckConstraint(
            "successful_rows + failed_rows <= total_rows",
            name="ck_import_batches_processed_rows",
        ),
        CheckConstraint(
            "("
            "status = 'pending' "
            "AND started_at IS NULL "
            "AND completed_at IS NULL"
            ") OR ("
            "status = 'processing' "
            "AND started_at IS NOT NULL "
            "AND completed_at IS NULL"
            ") OR ("
            "status IN ('completed', 'completed_with_errors') "
            "AND started_at IS NOT NULL "
            "AND completed_at IS NOT NULL"
            ") OR ("
            "status = 'failed' "
            "AND completed_at IS NOT NULL"
            ")",
            name="ck_import_batches_status_timestamps",
        ),
        CheckConstraint(
            "("
            "status = 'completed' "
            "AND successful_rows = total_rows "
            "AND failed_rows = 0"
            ") OR ("
            "status = 'completed_with_errors' "
            "AND failed_rows > 0 "
            "AND successful_rows + failed_rows = total_rows"
            ") OR ("
            "status IN ('pending', 'processing', 'failed')"
            ")",
            name="ck_import_batches_completed_counts",
        ),
        CheckConstraint(
            "("
            "started_at IS NULL "
            "OR started_at >= created_at"
            ") AND ("
            "completed_at IS NULL "
            "OR completed_at >= created_at"
            ") AND ("
            "started_at IS NULL "
            "OR completed_at IS NULL "
            "OR completed_at >= started_at"
            ")",
            name="ck_import_batches_timestamp_order",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )
    import_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    uploaded_by_id: Mapped[int] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        server_default="pending",
        nullable=False,
    )
    total_rows: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    successful_rows: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    failed_rows: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    error_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    uploaded_by: Mapped["User"] = relationship(
        "User",
        back_populates="import_batches",
    )
    errors: Mapped[list["ImportBatchError"]] = relationship(
        "ImportBatchError",
        back_populates="import_batch",
    )
    purchase_orders: Mapped[list["PurchaseOrder"]] = relationship(
        "PurchaseOrder",
        back_populates="import_batch",
    )

    goods_receipts: Mapped[list["GoodsReceipt"]] = relationship(
        "GoodsReceipt",
        back_populates="import_batch",
    )

    invoices: Mapped[list["Invoice"]] = relationship(
        "Invoice",
        back_populates="import_batch",
    )