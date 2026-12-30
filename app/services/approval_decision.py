from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.invoice_approval import InvoiceApproval
from app.repositories import user as user_repository


def decide_invoice_approval(
    db: Session,
    approval_id: int,
    reviewer_id: int,
    decision: str,
    note: str | None = None,
) -> InvoiceApproval:
    """Approve or reject a pending invoice approval."""

    if decision not in {"approved", "rejected"}:
        raise ValueError("Invalid approval decision.")

    # Find approval.
    approval = db.get(InvoiceApproval, approval_id)

    if approval is None:
        raise ValueError("Invoice approval not found.")

    if approval.status != "pending":
        raise ValueError("Invoice approval is not pending.")

    # Find reviewer.
    reviewer = user_repository.get_user_by_id(
        db,
        reviewer_id,
    )

    if reviewer is None:
        raise ValueError("Reviewer not found.")

    if not reviewer.is_active:
        raise ValueError("Reviewer account is inactive.")

    # Validate reviewer role.
    required_role = approval.approval_policy.required_role

    if reviewer.role != required_role:
        raise ValueError(
            "Reviewer does not have the required role."
        )

    invoice = approval.invoice

    if invoice.status != "submitted":
        raise ValueError("Invoice is not awaiting approval.")

    # Record decision.
    now = datetime.now(timezone.utc)

    approval.status = decision
    approval.reviewer_id = reviewer.id
    approval.decided_at = now
    approval.note = note

    # Update invoice status.
    invoice.status = decision

    try:
        db.commit()
        db.refresh(approval)

        return approval

    except Exception:
        db.rollback()
        raise