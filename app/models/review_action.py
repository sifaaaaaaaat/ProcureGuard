from sqlalchemy import ForeignKey, Integer, CheckConstraint, String, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.invoice_exception import InvoiceException
    from app.models.user import User

from app.db.base import Base

class ReviewAction(Base):
    __tablename__ = "review_actions"

    __table_args__ = (
        CheckConstraint(
            "action_type IN ("
            "'started_review', "
            "'requested_information', "
            "'resolved', "
            "'waived', "
            "'dismissed', "
            "'commented'"
            ")",
            name="ck_review_actions_action_type",
        ),

        CheckConstraint(
            "from_status IN ("
            "'open', 'in_review', 'waiting_for_information', "
            "'resolved', 'waived', 'dismissed'"
            ")",
            name="ck_review_actions_from_status",
        ),
        CheckConstraint(
            "to_status IN ("
            "'open', 'in_review', 'waiting_for_information', "
            "'resolved', 'waived', 'dismissed'"
            ")",
            name="ck_review_actions_to_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    exception_id: Mapped[int] = mapped_column(
        ForeignKey(
            "invoice_exceptions.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    reviewer_id: Mapped[int] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    action_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )


    from_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    to_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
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

    exception: Mapped["InvoiceException"] = relationship(
        "InvoiceException",
        back_populates="review_actions",
    )

    reviewer: Mapped["User"] = relationship(
        "User",
        back_populates="review_actions",
    )

   