from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.models.purchase_order import PurchaseOrder

def get_supplier_by_id(
    db: Session,
    supplier_id: int,
) -> Supplier | None:
    return db.get(Supplier, supplier_id)

def get_by_supplier_and_po_number(
    db: Session,
    supplier_id: int,
    po_number: str,
) -> PurchaseOrder | None:
    statement = select(PurchaseOrder).where(
        PurchaseOrder.supplier_id == supplier_id,
        PurchaseOrder.po_number == po_number,
    )

    return db.scalar(statement)

def create_purchase_order(
    db: Session,
    purchase_order: PurchaseOrder,
) -> PurchaseOrder:
    db.add(purchase_order)
    db.flush()

    return purchase_order