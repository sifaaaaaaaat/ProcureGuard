from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.supplier import Supplier
from app.schemas.supplier import SupplierCreate
from app.repositories import supplier as supplier_repository


def register_supplier(
    db: Session,
    supplier_data: SupplierCreate,
) -> Supplier:

    existing_supplier = supplier_repository.get_by_supplier_code(
        db,
        supplier_data.supplier_code,
    )

    if existing_supplier:
        raise ValueError("Supplier code already exists.")

    supplier = Supplier(**supplier_data.model_dump())

    try:
        supplier_repository.create_supplier(db, supplier)
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        raise ValueError("Supplier code already exists.") from exc

    return supplier