from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

class InvoiceLineCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    purchase_order_line_id: int | None = Field(
        default=None,
        gt=0,
    )

    item_code: str = Field(
        min_length=1,
        max_length=100,
    )

    description: str = Field(
        min_length=1,
        max_length=500,
    )

    quantity: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=3,
    )

    unit_price: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=4,
    )


class InvoiceCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    supplier_id: int = Field(gt=0)

    purchase_order_id: int = Field(gt=0)

    invoice_number: str = Field(
        min_length=1,
        max_length=100,
    )

    invoice_date: date

    due_date: date | None = None

    currency_code: str = Field(
        min_length=3,
        max_length=3,
    )

    tax_amount: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=18,
        decimal_places=2,
    )

    shipping_amount: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=18,
        decimal_places=2,
    )

    notes: str | None = None

    lines: list[InvoiceLineCreate] = Field(
        min_length=1,
    )

class InvoiceLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_order_line_id: int | None
    line_number: int
    item_code: str
    description: str
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_id: int
    purchase_order_id: int
    import_batch_id: int | None
    invoice_number: str
    normalized_invoice_number: str
    status: str
    invoice_date: date
    due_date: date | None
    currency_code: str
    subtotal: Decimal
    tax_amount: Decimal
    shipping_amount: Decimal
    total_amount: Decimal
    notes: str | None
    created_at: datetime
    updated_at: datetime
    lines: list[InvoiceLineResponse]

