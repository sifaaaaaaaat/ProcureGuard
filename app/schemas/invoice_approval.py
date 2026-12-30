from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InvoiceApprovalDecisionRequest(BaseModel):
    reviewer_id: int = Field(gt=0)
    note: str | None = Field(default=None, max_length=2000)

    @field_validator("note")
    @classmethod
    def normalize_note(cls, value: str | None) -> str | None:
        if value is None:
            return None

        return value.strip() or None


class InvoiceApprovalResponse(BaseModel):
    id: int
    invoice_id: int
    approval_policy_id: int
    reviewer_id: int | None
    status: str
    decided_at: datetime | None
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    