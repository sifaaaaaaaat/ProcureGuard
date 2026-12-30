from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

class SupplierCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )
    supplier_code: str = Field(
        min_length=1,
        max_length=50,
    )
    name: str = Field(
        min_length=1,
        max_length=200,
    )
    legal_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=250,
    )

    email: EmailStr | None = None

    phone: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
    )

class SupplierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_code: str
    name: str
    legal_name: str | None
    email: str | None
    phone: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

