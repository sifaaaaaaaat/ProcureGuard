from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field



class GoodsReceiptLineCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    purchase_order_line_id: int = Field(gt=0)

    quantity_received: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=3,
    )


class GoodsReceiptCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    purchase_order_id: int = Field(gt=0)

    receipt_number: str = Field(
        min_length=1,
        max_length=60,
    )

    notes: str | None = None

    lines: list[GoodsReceiptLineCreate] = Field(
        min_length=1,
    )

class GoodsReceiptLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_order_line_id: int
    line_number: int
    quantity_received: Decimal
    quantity_accepted: Decimal
    quantity_rejected: Decimal
    quantity_pending_inspection: Decimal


class GoodsReceiptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_order_id: int
    import_batch_id: int | None
    receipt_number: str
    status: str
    received_at: datetime
    notes: str | None
    created_at: datetime
    lines: list[GoodsReceiptLineResponse]

class GoodsReceiptInspectionLineUpdate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    goods_receipt_line_id: int = Field(gt=0)

    quantity_accepted: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=3,
    )

    quantity_rejected: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=3,
    )


class GoodsReceiptInspectionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lines: list[GoodsReceiptInspectionLineUpdate] = Field(
        min_length=1,
    )

