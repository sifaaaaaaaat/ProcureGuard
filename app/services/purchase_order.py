from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.purchase_order import PurchaseOrder, PurchaseOrderLine
from app.schemas.purchase_order import PurchaseOrderCreate
from app.repositories import purchase_order as purchase_order_repository


def create_purchase_order(
    db: Session,
    order_data: PurchaseOrderCreate,
) -> PurchaseOrder:

    # Check whether the supplier exists.
    supplier = purchase_order_repository.get_supplier_by_id(
        db,
        order_data.supplier_id,
    )

    if supplier is None:
        raise ValueError("Supplier not found.")

    if not supplier.is_active:
        raise ValueError("Cannot create an order for an inactive supplier.")

    # Check for duplicate PO numbers for this supplier.
    existing_order = (
        purchase_order_repository.get_by_supplier_and_po_number(
            db,
            order_data.supplier_id,
            order_data.po_number,
        )
    )

    if existing_order:
        raise ValueError(
            "Purchase order number already exists for this supplier."
        )

    # Create purchase order line items.
    lines = [
        PurchaseOrderLine(
            line_number=index,
            **line_data.model_dump(),
        )
        for index, line_data in enumerate(order_data.lines, start=1)
    ]

    # Create the purchase order.
    purchase_order = PurchaseOrder(
        supplier_id=order_data.supplier_id,
        import_batch_id=None,
        po_number=order_data.po_number,
        currency_code=order_data.currency_code,
        expected_delivery_date=order_data.expected_delivery_date,
        lines=lines,
    )

    try:
        purchase_order_repository.create_purchase_order(
            db,
            purchase_order,
        )

        db.commit()
        db.refresh(purchase_order)

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Purchase order could not be created because of a database constraint."
        ) from exc

    return purchase_order


