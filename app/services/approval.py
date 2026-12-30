from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.invoice_approval import InvoiceApproval
from app.repositories import approval as approval_repository
from app.services.invoice_matching import match_invoice


def request_invoice_approval(
    db: Session,
    invoice_id: int,
) -> InvoiceApproval:
    """Create a pending approval using the applicable policy."""

    invoice = db.get(Invoice, invoice_id)

    if invoice is None:
        raise ValueError("Invoice not found.")

    if invoice.status in ("approved", "rejected", "paid"):
        raise ValueError(
            "This invoice cannot be submitted for approval."
        )

    existing = approval_repository.get_approval_by_invoice_id(
        db,
        invoice_id,
    )

    if existing is not None:
        if existing.status == "pending":
            return existing

        raise ValueError(
            "An approval decision already exists for this invoice."
        )

    # Run three-way matching before approval.
    exceptions = match_invoice(db, invoice_id)

    active_statuses = {
        "open",
        "in_review",
        "waiting_for_information",
    }

    if any(
        exception.status in active_statuses
        for exception in exceptions
    ):
        raise ValueError(
            "Active invoice exceptions must be resolved before approval."
        )

    # Find the applicable approval policy.
    policy = approval_repository.get_policy_for_amount(
        db,
        invoice.total_amount,
        invoice.currency_code,
    )

    if policy is None:
        raise ValueError(
            "No active approval policy matches this invoice."
        )

    try:
        approval = approval_repository.create_invoice_approval(
            db,
            invoice.id,
            policy.id,
        )

        invoice.status = "submitted"

        db.commit()
        db.refresh(approval)

        return approval

    except Exception:
        db.rollback()
        raise