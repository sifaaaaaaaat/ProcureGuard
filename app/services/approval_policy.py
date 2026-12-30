from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.approval_policy import ApprovalPolicy
from app.repositories import approval as approval_repository
from app.schemas.approval_policy import (
    ApprovalPolicyCreate,
    ApprovalPolicyUpdate,
)


def create_policy(
    db: Session,
    policy_data: ApprovalPolicyCreate,
) -> ApprovalPolicy:
    """Create an approval policy."""

    policies = approval_repository.get_approval_policies(db)

    name = policy_data.name.strip()
    currency = policy_data.currency_code.strip().upper()

    for existing in policies:
        if existing.name.lower() == name.lower():
            raise ValueError("An approval policy with this name already exists.")

        if (
            existing.currency_code == currency
            and existing.threshold_amount == policy_data.threshold_amount
        ):
            raise ValueError(
                "A policy already exists for this currency and threshold."
            )

    policy = ApprovalPolicy(
        name=name,
        description=policy_data.description,
        threshold_amount=policy_data.threshold_amount,
        currency_code=currency,
        required_role=policy_data.required_role,
        is_active=policy_data.is_active,
    )

    try:
        approval_repository.create_approval_policy(db, policy)
        db.commit()
        db.refresh(policy)
        return policy

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Approval policy conflicts with an existing policy."
        ) from exc


def update_policy(
    db: Session,
    policy_id: int,
    policy_data: ApprovalPolicyUpdate,
) -> ApprovalPolicy:
    """Update an existing approval policy."""

    policy = approval_repository.get_approval_policy_by_id(
        db,
        policy_id,
    )

    if policy is None:
        raise ValueError("Approval policy not found.")

    updates = policy_data.model_dump(exclude_unset=True)

    if not updates:
        return policy

    required_fields = {
        "name",
        "threshold_amount",
        "currency_code",
        "required_role",
        "is_active",
    }

    for field in required_fields:
        if field in updates and updates[field] is None:
            raise ValueError(f"{field} cannot be null.")

    if "name" in updates:
        updates["name"] = updates["name"].strip()

        if not updates["name"]:
            raise ValueError("Policy name cannot be empty.")

    if "currency_code" in updates:
        updates["currency_code"] = (
            updates["currency_code"].strip().upper()
        )

    new_name = updates.get("name", policy.name)
    new_currency = updates.get("currency_code", policy.currency_code)
    new_threshold = updates.get(
        "threshold_amount",
        policy.threshold_amount,
    )

    policies = approval_repository.get_approval_policies(db)

    for existing in policies:
        if existing.id == policy.id:
            continue

        if existing.name.lower() == new_name.lower():
            raise ValueError(
                "An approval policy with this name already exists."
            )

        if (
            existing.currency_code == new_currency
            and existing.threshold_amount == new_threshold
        ):
            raise ValueError(
                "A policy already exists for this currency and threshold."
            )

    try:
        approval_repository.update_approval_policy(
            db,
            policy,
            updates,
        )

        db.commit()
        db.refresh(policy)

        return policy

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Approval policy conflicts with an existing policy."
        ) from exc


    