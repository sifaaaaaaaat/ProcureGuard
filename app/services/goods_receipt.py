from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.goods_receipt import GoodsReceipt, GoodsReceiptLine
from app.schemas.goods_receipt import GoodsReceiptCreate
from app.repositories import goods_receipt as goods_receipt_repository
from app.schemas.goods_receipt import GoodsReceiptInspectionUpdate



def create_goods_receipt(
    db: Session,
    receipt_data: GoodsReceiptCreate,
) -> GoodsReceipt:

    # Check whether the purchase order exists.
    purchase_order = (
        goods_receipt_repository.get_purchase_order_by_id(
            db,
            receipt_data.purchase_order_id,
        )
    )

    if purchase_order is None:
        raise ValueError("Purchase order not found.")

    # Check for duplicate receipt numbers.
    existing_receipt = (
        goods_receipt_repository.get_by_purchase_order_and_receipt_number(
            db,
            receipt_data.purchase_order_id,
            receipt_data.receipt_number,
        )
    )

    if existing_receipt:
        raise ValueError(
            "Receipt number already exists for this purchase order."
        )

    # Prevent the same PO line from appearing twice.
    line_ids = [
        line.purchase_order_line_id
        for line in receipt_data.lines
    ]

    if len(line_ids) != len(set(line_ids)):
        raise ValueError(
            "A purchase order line can appear only once in a receipt."
        )

    # Check that all selected lines belong to this purchase order.
    purchase_order_lines = (
        goods_receipt_repository.get_purchase_order_lines(
            db,
            receipt_data.purchase_order_id,
            line_ids,
        )
    )

    if len(purchase_order_lines) != len(line_ids):
        raise ValueError(
            "One or more purchase order lines do not belong to this purchase order."
        )

    po_lines_by_id = {
    line.id: line
    for line in purchase_order_lines
}

    for receipt_line in receipt_data.lines:
        po_line = po_lines_by_id[
            receipt_line.purchase_order_line_id
        ]

        previously_received = (
            goods_receipt_repository.get_total_received_quantity(
                db,
                receipt_line.purchase_order_line_id,
            )
        )

        remaining_quantity = (
            po_line.ordered_quantity - previously_received
        )

        if receipt_line.quantity_received > remaining_quantity:
            raise ValueError(
                f"Received quantity exceeds remaining quantity "
                f"for purchase order line "
                f"{receipt_line.purchase_order_line_id}. "
                f"Remaining: {remaining_quantity}."
            )

    # Create receipt line items.
    lines = [
        GoodsReceiptLine(
            line_number=index,
            purchase_order_line_id=line.purchase_order_line_id,
            quantity_received=line.quantity_received,
        )
        for index, line in enumerate(receipt_data.lines, start=1)
    ]

    # Create the goods receipt.
    goods_receipt = GoodsReceipt(
        purchase_order_id=receipt_data.purchase_order_id,
        import_batch_id=None,
        receipt_number=receipt_data.receipt_number,
        notes=receipt_data.notes,
        lines=lines,
    )

    try:
        goods_receipt_repository.create_goods_receipt(
            db,
            goods_receipt,
        )

        db.commit()
        db.refresh(goods_receipt)

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Goods receipt could not be created because of a database constraint."
        ) from exc

    return goods_receipt

def inspect_goods_receipt(
    db: Session,
    goods_receipt_id: int,
    inspection_data: GoodsReceiptInspectionUpdate,
) -> GoodsReceipt:

    goods_receipt = (
        goods_receipt_repository.get_goods_receipt_by_id(
            db,
            goods_receipt_id,
        )
    )

    if goods_receipt is None:
        raise ValueError("Goods receipt not found.")

    if goods_receipt.status != "draft":
        raise ValueError(
            "Only draft goods receipts can be inspected."
        )

    line_ids = [
        line.goods_receipt_line_id
        for line in inspection_data.lines
    ]

    if len(line_ids) != len(set(line_ids)):
        raise ValueError(
            "A goods receipt line can only appear once per inspection."
        )

    receipt_lines_by_id = {
        line.id: line
        for line in goods_receipt.lines
    }

    for inspection_line in inspection_data.lines:
        receipt_line = receipt_lines_by_id.get(
            inspection_line.goods_receipt_line_id
        )

        if receipt_line is None:
            raise ValueError(
                "One or more lines do not belong to this goods receipt."
            )

        inspected_quantity = (
            inspection_line.quantity_accepted
            + inspection_line.quantity_rejected
        )

        if inspected_quantity > receipt_line.quantity_received:
            raise ValueError(
                f"Accepted and rejected quantities exceed "
                f"received quantity for line {receipt_line.id}."
            )

    try:
        for inspection_line in inspection_data.lines:
            receipt_line = receipt_lines_by_id[
                inspection_line.goods_receipt_line_id
            ]

            receipt_line.quantity_accepted = (
                inspection_line.quantity_accepted
            )

            receipt_line.quantity_rejected = (
                inspection_line.quantity_rejected
            )

        db.commit()
        db.refresh(goods_receipt)

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Goods receipt inspection failed."
        ) from exc

    return goods_receipt

def post_goods_receipt(
    db: Session,
    goods_receipt_id: int,
) -> GoodsReceipt:

    goods_receipt = (
        goods_receipt_repository.get_goods_receipt_by_id(
            db,
            goods_receipt_id,
        )
    )

    if goods_receipt is None:
        raise ValueError("Goods receipt not found.")

    if goods_receipt.status != "draft":
        raise ValueError(
            "Only draft goods receipts can be posted."
        )

    if not goods_receipt.lines:
        raise ValueError(
            "Cannot post a goods receipt without lines."
        )

    for line in goods_receipt.lines:
        if line.quantity_pending_inspection > 0:
            raise ValueError(
                f"Goods receipt line {line.id} "
                f"still has {line.quantity_pending_inspection} "
                f"units pending inspection."
            )

    try:
        goods_receipt.status = "posted"

        db.commit()
        db.refresh(goods_receipt)

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Goods receipt could not be posted."
        ) from exc

    return goods_receipt

