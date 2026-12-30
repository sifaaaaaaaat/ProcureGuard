from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.purchase_order import PurchaseOrder, PurchaseOrderLine

def get_purchase_order_by_id(
    db: Session,
    purchase_order_id: int,
) -> PurchaseOrder | None:
    return db.get(PurchaseOrder, purchase_order_id)


def get_by_supplier_and_invoice_number(
    db: Session,
    supplier_id: int,
    normalized_invoice_number: str,
) -> Invoice | None:
    statement = select(Invoice).where(
        Invoice.supplier_id == supplier_id,
        Invoice.normalized_invoice_number == normalized_invoice_number,
    )

    return db.scalar(statement)


def get_purchase_order_lines(
    db: Session,
    purchase_order_id: int,
    line_ids: list[int],
) -> list[PurchaseOrderLine]:
    if not line_ids:
        return []

    statement = select(PurchaseOrderLine).where(
        PurchaseOrderLine.purchase_order_id == purchase_order_id,
        PurchaseOrderLine.id.in_(line_ids),
    )

    return list(db.scalars(statement).all())

def create_invoice(
    db: Session,
    invoice: Invoice,
) -> Invoice:
    db.add(invoice)
    db.flush()

    return invoice

