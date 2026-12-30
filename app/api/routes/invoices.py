from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.invoice import InvoiceCreate, InvoiceResponse
from app.services.invoice import create_invoice
from app.services.invoice_matching import match_invoice
from app.services.approval import request_invoice_approval

router = APIRouter(
    prefix="/invoices",
    tags=["Invoices"],
)

@router.post(
    "/",
    response_model=InvoiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_invoice_endpoint(
    invoice_data: InvoiceCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_invoice(db, invoice_data)

    except ValueError as exc:
        message = str(exc)

        if message == "Purchase order not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        ) from exc


@router.post("/{invoice_id}/match")
def run_invoice_matching(
    invoice_id: int,
    db: Session = Depends(get_db),
):
    try:
        exceptions = match_invoice(db, invoice_id)

    except ValueError as exc:
        detail = str(exc)

        if detail == "Invoice not found.":
            status_code = 404
        elif detail == "Rejected invoices cannot be matched.":
            status_code = 409
        else:
            status_code = 400

        raise HTTPException(
            status_code=status_code,
            detail=detail,
        )

    active_statuses = {
        "open",
        "in_review",
        "waiting_for_information",
    }

    active_exceptions = [
        exception
        for exception in exceptions
        if exception.status in active_statuses
    ]

    return {
        "invoice_id": invoice_id,
        "has_exceptions": len(active_exceptions) > 0,
        "exception_count": len(active_exceptions),
        "total_exception_count": len(exceptions),
        "exceptions": [
            {
                "id": exception.id,
                "invoice_line_id": exception.invoice_line_id,
                "rule_code": exception.rule_code,
                "title": exception.title,
                "description": exception.description,
                "severity": exception.severity,
                "status": exception.status,
                "expected_quantity": (
                    str(exception.expected_quantity)
                    if exception.expected_quantity is not None
                    else None
                ),
                "actual_quantity": (
                    str(exception.actual_quantity)
                    if exception.actual_quantity is not None
                    else None
                ),
                "expected_unit_price": (
                    str(exception.expected_unit_price)
                    if exception.expected_unit_price is not None
                    else None
                ),
                "actual_unit_price": (
                    str(exception.actual_unit_price)
                    if exception.actual_unit_price is not None
                    else None
                ),
                "variance_amount": (
                    str(exception.variance_amount)
                    if exception.variance_amount is not None
                    else None
                ),
                "currency_code": exception.currency_code,
            }
            for exception in exceptions
        ],
    }

@router.post("/{invoice_id}/request-approval")
def submit_invoice_for_approval(
    invoice_id: int,
    db: Session = Depends(get_db),
):
    try:
        approval = request_invoice_approval(
            db,
            invoice_id,
        )

    except ValueError as exc:
        detail = str(exc)

        status_code = (
            404 if detail == "Invoice not found." else 409
        )

        raise HTTPException(
            status_code=status_code,
            detail=detail,
        )

    return {
        "id": approval.id,
        "invoice_id": approval.invoice_id,
        "approval_policy_id": approval.approval_policy_id,
        "status": approval.status,
        "created_at": approval.created_at,
    }