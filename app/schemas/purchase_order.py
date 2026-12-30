from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PurchaseOrderLineCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    item_code: str = Field(
        min_length=1,
        max_length=100,
    )

    description: str = Field(
        min_length=1,
        max_length=500,
    )

    ordered_quantity: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=3,
    )

    unit_price: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=4,
    )


class PurchaseOrderCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    supplier_id: int = Field(gt=0)

    po_number: str = Field(
        min_length=1,
        max_length=60,
    )

    currency_code: str = Field(
        default="USD",
        min_length=3,
        max_length=3,
    )

    expected_delivery_date: date | None = None

    lines: list[PurchaseOrderLineCreate] = Field(
        min_length=1,
    )


class PurchaseOrderLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    line_number: int
    item_code: str
    description: str
    ordered_quantity: Decimal
    unit_price: Decimal


class PurchaseOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_id: int
    import_batch_id: int | None
    po_number: str
    status: str
    currency_code: str
    ordered_at: datetime
    expected_delivery_date: date | None
    created_at: datetime
    updated_at: datetime
    lines: list[PurchaseOrderLineResponse]


