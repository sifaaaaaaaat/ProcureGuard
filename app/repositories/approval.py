from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.approval_policy import ApprovalPolicy
from app.models.invoice_approval import InvoiceApproval


def get_policy_for_amount(
    db: Session,
    amount: Decimal,
    currency_code: str,
) -> ApprovalPolicy | None:
    """Find the applicable active approval policy."""

    statement = (
        select(ApprovalPolicy)
        .where(
            ApprovalPolicy.is_active.is_(True),
            ApprovalPolicy.currency_code == currency_code.upper(),
            ApprovalPolicy.threshold_amount <= amount,
        )
        .order_by(
            ApprovalPolicy.threshold_amount.desc()
        )
        .limit(1)
    )

    return db.scalar(statement)


def get_approval_by_invoice_id(
    db: Session,
    invoice_id: int,
) -> InvoiceApproval | None:
    """Find an existing approval for an invoice."""

    statement = select(InvoiceApproval).where(
        InvoiceApproval.invoice_id == invoice_id
    )

    return db.scalar(statement)


def create_invoice_approval(
    db: Session,
    invoice_id: int,
    approval_policy_id: int,
) -> InvoiceApproval:
    """Create a pending invoice approval."""

    approval = InvoiceApproval(
        invoice_id=invoice_id,
        approval_policy_id=approval_policy_id,
        status="pending",
        reviewer_id=None,
        decided_at=None,
    )

    db.add(approval)
    db.flush()

    return approval


def get_pending_approvals(
    db: Session,
    limit: int = 50,
    offset: int = 0,
) -> list[InvoiceApproval]:
    """Retrieve pending invoice approvals with related data."""

    from sqlalchemy.orm import joinedload

    statement = (
        select(InvoiceApproval)
        .options(
            joinedload(InvoiceApproval.invoice),
            joinedload(InvoiceApproval.approval_policy),
        )
        .where(InvoiceApproval.status == "pending")
        .order_by(InvoiceApproval.created_at.asc())
        .limit(limit)
        .offset(offset)
    )

    return list(db.scalars(statement).all())

def get_approval_policy_by_id(
    db: Session,
    policy_id: int,
) -> ApprovalPolicy | None:
    return db.get(ApprovalPolicy, policy_id)


def get_approval_policies(
    db: Session,
    active_only: bool = False,
) -> list[ApprovalPolicy]:
    statement = select(ApprovalPolicy)

    if active_only:
        statement = statement.where(
            ApprovalPolicy.is_active.is_(True)
        )

    statement = statement.order_by(
        ApprovalPolicy.currency_code,
        ApprovalPolicy.threshold_amount,
    )

    return list(db.scalars(statement).all())


def create_approval_policy(
    db: Session,
    policy: ApprovalPolicy,
) -> ApprovalPolicy:
    db.add(policy)
    db.flush()
    return policy


def update_approval_policy(
    db: Session,
    policy: ApprovalPolicy,
    updates: dict,
) -> ApprovalPolicy:
    for field, value in updates.items():
        setattr(policy, field, value)

    db.flush()
    return policy

