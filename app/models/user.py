from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    String,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.review_action import ReviewAction
    from app.models.invoice_approval import InvoiceApproval

from app.models.import_batch import ImportBatch
from app.db.base import Base



class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        UniqueConstraint(
            "email",
            name="uq_users_email",
        ),
        CheckConstraint(
            "role IN ('ap_clerk', 'department_manager', "
            "'finance_manager', 'senior_finance', 'admin')",
            name="ck_users_role",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    full_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(30),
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

    def __repr__(self) -> str:
        return (
            f"<User "
            f"id={self.id} "
            f"email={self.email!r} "
            f"role={self.role!r}>"
        )

    review_actions: Mapped[list["ReviewAction"]] = relationship(
        "ReviewAction",
        back_populates="reviewer",
    )
    invoice_approvals: Mapped[list["InvoiceApproval"]] = relationship(
        "InvoiceApproval",
        back_populates="reviewer",
    )
    import_batches: Mapped[list["ImportBatch"]] = relationship(
        "ImportBatch",
        back_populates="uploaded_by",
    )