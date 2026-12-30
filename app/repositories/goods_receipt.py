from sqlalchemy import select
from sqlalchemy.orm import Session
from decimal import Decimal

from sqlalchemy import func
from app.models.goods_receipt import GoodsReceiptLine

from app.models.goods_receipt import GoodsReceipt
from app.models.purchase_order import PurchaseOrder, PurchaseOrderLine

def get_purchase_order_by_id(
    db: Session,
    purchase_order_id: int,
) -> PurchaseOrder | None:
    return db.get(PurchaseOrder, purchase_order_id)

def get_by_purchase_order_and_receipt_number(
    db: Session,
    purchase_order_id: int,
    receipt_number: str,
) -> GoodsReceipt | None:
    statement = select(GoodsReceipt).where(
        GoodsReceipt.purchase_order_id == purchase_order_id,
        GoodsReceipt.receipt_number == receipt_number,
    )

    return db.scalar(statement)


def get_purchase_order_lines(
    db: Session,
    purchase_order_id: int,
    line_ids: list[int],
) -> list[PurchaseOrderLine]:
    statement = select(PurchaseOrderLine).where(
        PurchaseOrderLine.purchase_order_id == purchase_order_id,
        PurchaseOrderLine.id.in_(line_ids),
    )

    return list(db.scalars(statement).all())

def create_goods_receipt(
    db: Session,
    goods_receipt: GoodsReceipt,
) -> GoodsReceipt:
    db.add(goods_receipt)
    db.flush()

    return goods_receipt

def get_total_received_quantity(
    db: Session,
    purchase_order_line_id: int,
) -> Decimal:
    statement = (
        select(func.sum(GoodsReceiptLine.quantity_received))
        .join(
            GoodsReceipt,
            GoodsReceipt.id == GoodsReceiptLine.goods_receipt_id,
        )
        .where(
            GoodsReceiptLine.purchase_order_line_id
            == purchase_order_line_id,
            GoodsReceipt.status != "cancelled",
        )
    )

    total = db.scalar(statement)

    return total if total is not None else Decimal("0")


def get_goods_receipt_by_id(
    db: Session,
    goods_receipt_id: int,
) -> GoodsReceipt | None:
    statement = select(GoodsReceipt).where(
        GoodsReceipt.id == goods_receipt_id
    )

    return db.scalar(statement)