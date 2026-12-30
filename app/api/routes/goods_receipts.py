from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.goods_receipt import (
    GoodsReceiptCreate,
    GoodsReceiptResponse,
    GoodsReceiptInspectionUpdate,
)
from app.services.goods_receipt import (
    create_goods_receipt,
    inspect_goods_receipt,
    post_goods_receipt,
)

router = APIRouter(
    prefix="/goods-receipts",
    tags=["Goods Receipts"],
)

@router.post(
    "/",
    response_model=GoodsReceiptResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_goods_receipt_endpoint(
    receipt_data: GoodsReceiptCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_goods_receipt(db, receipt_data)

    except ValueError as exc:
        message = str(exc)

        if message == "Purchase order not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        ) from exc


from app.services.goods_receipt import (
    create_goods_receipt,
    inspect_goods_receipt,
    post_goods_receipt,
)

@router.post(
    "/{goods_receipt_id}/post",
    response_model=GoodsReceiptResponse,
)
def post_goods_receipt_endpoint(
    goods_receipt_id: int,
    db: Session = Depends(get_db),
):
    try:
        return post_goods_receipt(
            db,
            goods_receipt_id,
        )

    except ValueError as exc:
        message = str(exc)

        if message == "Goods receipt not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        ) from exc


@router.patch(
    "/{goods_receipt_id}/inspection",
    response_model=GoodsReceiptResponse,
)
def inspect_goods_receipt_endpoint(
    goods_receipt_id: int,
    inspection_data: GoodsReceiptInspectionUpdate,
    db: Session = Depends(get_db),
):
    try:
        return inspect_goods_receipt(
            db,
            goods_receipt_id,
            inspection_data,
        )

    except ValueError as exc:
        message = str(exc)

        if message == "Goods receipt not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        ) from exc

    