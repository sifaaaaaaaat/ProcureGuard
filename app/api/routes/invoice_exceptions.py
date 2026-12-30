from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import invoice_exception as exception_repository
from app.schemas.invoice_exception import InvoiceExceptionResponse


router = APIRouter(
    prefix="/invoice-exceptions",
    tags=["Invoice Exceptions"],
)


@router.get("/", response_model=list[InvoiceExceptionResponse])
def list_invoice_exceptions(
    status: Literal[
        "open",
        "in_review",
        "waiting_for_information",
        "resolved",
        "waived",
        "dismissed",
    ] | None = None,
    severity: Literal[
        "low", "medium", "high", "critical"
    ] | None = None,
    invoice_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return exception_repository.get_exceptions(
        db=db,
        status=status,
        severity=severity,
        invoice_id=invoice_id,
        limit=limit,
        offset=offset,
    )


@router.get("/{exception_id}", response_model=InvoiceExceptionResponse)
def get_invoice_exception(
    exception_id: int,
    db: Session = Depends(get_db),
):
    exception = exception_repository.get_exception_by_id(
        db,
        exception_id,
    )

    if exception is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice exception not found.",
        )

    return exception

