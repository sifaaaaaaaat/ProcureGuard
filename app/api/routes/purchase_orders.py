from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.purchase_order import (
    PurchaseOrderCreate,
    PurchaseOrderResponse,
)
from app.services.purchase_order import create_purchase_order


router = APIRouter(
    prefix="/purchase-orders",
    tags=["Purchase Orders"],
)

@router.post(
    "/",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_purchase_order_endpoint(
    order_data: PurchaseOrderCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_purchase_order(db, order_data)

    except ValueError as exc:
        message = str(exc)

        if message == "Supplier not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        ) from exc



    