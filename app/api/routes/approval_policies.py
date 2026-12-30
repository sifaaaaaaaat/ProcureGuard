from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import approval as approval_repository
from app.schemas.approval_policy import (
    ApprovalPolicyCreate,
    ApprovalPolicyUpdate,
    ApprovalPolicyResponse,
)
from app.services.approval_policy import (
    create_policy,
    update_policy,
)


router = APIRouter(
    prefix="/approval-policies",
    tags=["Approval Policies"],
)


@router.post(
    "/",
    response_model=ApprovalPolicyResponse,
    status_code=201,
)
def create_approval_policy(
    policy_data: ApprovalPolicyCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_policy(db, policy_data)

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )


@router.get(
    "/",
    response_model=list[ApprovalPolicyResponse],
)
def list_approval_policies(
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    return approval_repository.get_approval_policies(
        db,
        active_only=active_only,
    )


@router.get(
    "/{policy_id}",
    response_model=ApprovalPolicyResponse,
)
def get_approval_policy(
    policy_id: int,
    db: Session = Depends(get_db),
):
    policy = approval_repository.get_approval_policy_by_id(
        db,
        policy_id,
    )

    if policy is None:
        raise HTTPException(
            status_code=404,
            detail="Approval policy not found.",
        )

    return policy


@router.patch(
    "/{policy_id}",
    response_model=ApprovalPolicyResponse,
)
def update_approval_policy(
    policy_id: int,
    policy_data: ApprovalPolicyUpdate,
    db: Session = Depends(get_db),
):
    try:
        return update_policy(
            db,
            policy_id,
            policy_data,
        )

    except ValueError as exc:
        detail = str(exc)

        status_code = (
            404 if detail == "Approval policy not found." else 409
        )

        raise HTTPException(
            status_code=status_code,
            detail=detail,
        )


    