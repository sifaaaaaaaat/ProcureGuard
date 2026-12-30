from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.invoice_exception import InvoiceException


def get_exception_by_id(
    db: Session,
    exception_id: int,
) -> InvoiceException | None:
    return db.get(InvoiceException, exception_id)


def get_exceptions(
    db: Session,
    status: str | None = None,
    severity: str | None = None,
    invoice_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[InvoiceException]:

    statement = select(InvoiceException)

    if status:
        statement = statement.where(
            InvoiceException.status == status
        )

    if severity:
        statement = statement.where(
            InvoiceException.severity == severity
        )

    if invoice_id is not None:
        statement = statement.where(
            InvoiceException.invoice_id == invoice_id
        )

    statement = (
        statement
        .order_by(
            InvoiceException.created_at.desc(),
            InvoiceException.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )

    return list(db.scalars(statement).all())



