from sqlalchemy import Integer, ForeignKey, CheckConstraint, String, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.models.import_batch import ImportBatch


from app.db.base import Base


class ImportBatchError(Base):
    __tablename__ = "import_batch_errors"

    __table_args__ = (
        CheckConstraint(
            "row_number > 0",
            name="ck_import_batch_errors_row_number",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )
    import_batch_id: Mapped[int] = mapped_column(
        ForeignKey(
            "import_batches.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )
    row_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    field_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    error_code: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )
    error_message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    import_batch: Mapped["ImportBatch"] = relationship(
        "ImportBatch",
        back_populates="errors",
    )