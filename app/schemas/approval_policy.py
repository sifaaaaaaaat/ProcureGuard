from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ApprovalRole = Literal[
    "department_manager",
    "finance_manager",
    "senior_finance",
]


class ApprovalPolicyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    threshold_amount: Decimal = Field(ge=0, max_digits=18, decimal_places=2)
    currency_code: str = Field(min_length=3, max_length=3)
    required_role: ApprovalRole
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Policy name cannot be empty.")
        return value

    @field_validator("currency_code")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.strip().upper()


class ApprovalPolicyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    threshold_amount: Decimal | None = Field(
        default=None, ge=0, max_digits=18, decimal_places=2
    )
    currency_code: str | None = Field(
        default=None, min_length=3, max_length=3
    )
    required_role: ApprovalRole | None = None
    is_active: bool | None = None


class ApprovalPolicyResponse(BaseModel):
    id: int
    name: str
    description: str | None
    threshold_amount: Decimal
    currency_code: str
    required_role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


    