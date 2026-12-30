from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.invoice import Invoice, InvoiceLine
from app.schemas.invoice import InvoiceCreate
from app.repositories import invoice as invoice_repository


def normalize_invoice_number(invoice_number: str) -> str:
    return " ".join(invoice_number.strip().split()).upper()

def create_invoice(
    db: Session,
    invoice_data: InvoiceCreate,
) -> Invoice:

    # Check whether the purchase order exists.
    purchase_order = invoice_repository.get_purchase_order_by_id(
        db,
        invoice_data.purchase_order_id,
    )

    if purchase_order is None:
        raise ValueError("Purchase order not found.")

    # Verify that the supplier matches the purchase order.
    if purchase_order.supplier_id != invoice_data.supplier_id:
        raise ValueError(
            "Invoice supplier does not match the purchase order supplier."
        )

    # Verify that the currency matches the purchase order.
    currency_code = invoice_data.currency_code.strip().upper()

    if purchase_order.currency_code.upper() != currency_code:
        raise ValueError(
            "Invoice currency does not match the purchase order currency."
        )

    # Normalize the invoice number.
    normalized_number = normalize_invoice_number(
        invoice_data.invoice_number
    )

    # Check for duplicate invoices.
    existing_invoice = (
        invoice_repository.get_by_supplier_and_invoice_number(
            db,
            invoice_data.supplier_id,
            normalized_number,
        )
    )

    if existing_invoice:
        raise ValueError(
            "Invoice number already exists for this supplier."
        )

    # Validate purchase order line references.
    line_ids = [
        line.purchase_order_line_id
        for line in invoice_data.lines
        if line.purchase_order_line_id is not None
    ]

    purchase_order_lines = (
        invoice_repository.get_purchase_order_lines(
            db,
            invoice_data.purchase_order_id,
            line_ids,
        )
    )

    if len(purchase_order_lines) != len(line_ids):
        raise ValueError(
            "One or more invoice lines do not belong to this purchase order."
        )

    # Calculate invoice line totals.
    invoice_lines = []

    for index, line_data in enumerate(invoice_data.lines, start=1):

        line_total = (
            line_data.quantity * line_data.unit_price
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        invoice_line = InvoiceLine(
            line_number=index,
            purchase_order_line_id=line_data.purchase_order_line_id,
            item_code=line_data.item_code,
            description=line_data.description,
            quantity=line_data.quantity,
            unit_price=line_data.unit_price,
            line_total=line_total,
        )

        invoice_lines.append(invoice_line)

    # Calculate subtotal.
    subtotal = sum(
        (line.line_total for line in invoice_lines),
        Decimal("0.00"),
    )

    # Calculate invoice total.
    total_amount = (
        subtotal
        + invoice_data.tax_amount
        + invoice_data.shipping_amount
    )

    # Create invoice.
    invoice = Invoice(
        supplier_id=invoice_data.supplier_id,
        purchase_order_id=invoice_data.purchase_order_id,
        import_batch_id=None,
        invoice_number=invoice_data.invoice_number,
        normalized_invoice_number=normalized_number,
        invoice_date=invoice_data.invoice_date,
        due_date=invoice_data.due_date,
        currency_code=currency_code,
        subtotal=subtotal,
        tax_amount=invoice_data.tax_amount,
        shipping_amount=invoice_data.shipping_amount,
        total_amount=total_amount,
        notes=invoice_data.notes,
        lines=invoice_lines,
    )

    try:
        invoice_repository.create_invoice(db, invoice)

        db.commit()
        db.refresh(invoice)

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Invoice could not be created because of a database constraint."
        ) from exc

    return invoice


