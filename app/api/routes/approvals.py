from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import approval as approval_repository
from app.schemas.invoice_approval import (
    InvoiceApprovalDecisionRequest,
    InvoiceApprovalResponse,
)
from app.services.approval_decision import decide_invoice_approval


router = APIRouter(
    prefix="/approvals",
    tags=["Approvals"],
)



@router.get("/pending")
def list_pending_approvals(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    approvals = approval_repository.get_pending_approvals(
        db,
        limit=limit,
        offset=offset,
    )

    return {
        "count": len(approvals),
        "approvals": [
            {
                "approval_id": approval.id,
                "invoice_id": approval.invoice_id,
                "invoice_number": approval.invoice.invoice_number,
                "supplier_name": approval.invoice.supplier.name,
                "total_amount": str(approval.invoice.total_amount),
                "currency_code": approval.invoice.currency_code,
                "policy_name": approval.approval_policy.name,
                "required_role": approval.approval_policy.required_role,
                "status": approval.status,
                "created_at": approval.created_at,
            }
            for approval in approvals
        ],
    }




def process_approval_decision(
    approval_id: int,
    decision: str,
    decision_data: InvoiceApprovalDecisionRequest,
    db: Session,
):
    try:
        return decide_invoice_approval(
            db=db,
            approval_id=approval_id,
            reviewer_id=decision_data.reviewer_id,
            decision=decision,
            note=decision_data.note,
        )

    except ValueError as exc:
        detail = str(exc)

        not_found_errors = {
            "Invoice approval not found.",
            "Reviewer not found.",
        }

        forbidden_errors = {
            "Reviewer account is inactive.",
            "Reviewer does not have the required role.",
        }

        if detail in not_found_errors:
            status_code = 404
        elif detail in forbidden_errors:
            status_code = 403
        else:
            status_code = 409

        raise HTTPException(
            status_code=status_code,
            detail=detail,
        )




@router.post(
    "/{approval_id}/approve",
    response_model=InvoiceApprovalResponse,
)
def approve_invoice(
    approval_id: int,
    decision_data: InvoiceApprovalDecisionRequest,
    db: Session = Depends(get_db),
):
    return process_approval_decision(
        approval_id,
        "approved",
        decision_data,
        db,
    )




@router.post(
    "/{approval_id}/reject",
    response_model=InvoiceApprovalResponse,
)
def reject_invoice(
    approval_id: int,
    decision_data: InvoiceApprovalDecisionRequest,
    db: Session = Depends(get_db),
):
    return process_approval_decision(
        approval_id,
        "rejected",
        decision_data,
        db,
    )