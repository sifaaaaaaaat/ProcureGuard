from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.supplier import Supplier


def get_by_supplier_code(
    db: Session,
    supplier_code: str,
) -> Supplier | None:
    statement = select(Supplier).where(
        Supplier.supplier_code == supplier_code
    )

    return db.scalar(statement)

def create_supplier(
    db: Session,
    supplier: Supplier,
) -> Supplier:
    db.add(supplier)
    db.flush()
    db.refresh(supplier)

    return supplier