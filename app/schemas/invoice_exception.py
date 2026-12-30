from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class InvoiceExceptionResponse(BaseModel):
    id: int
    invoice_id: int
    invoice_line_id: int | None

    rule_code: str
    fingerprint: str
    title: str
    description: str

    severity: str
    status: str

    expected_quantity: Decimal | None
    actual_quantity: Decimal | None

    expected_unit_price: Decimal | None
    actual_unit_price: Decimal | None

    variance_amount: Decimal | None
    currency_code: str | None

    evidence: dict

    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None

    model_config = ConfigDict(from_attributes=True)

    