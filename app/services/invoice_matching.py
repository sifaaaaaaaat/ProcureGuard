from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.invoice_exception import InvoiceException
from app.repositories import invoice_matching as matching_repository


def money(value: Decimal) -> Decimal:
    """Round a monetary value to two decimal places."""

    return value.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def save_matching_exception(
    db: Session,
    existing_exceptions: dict,
    seen_fingerprints: set[str],
    invoice: Invoice,
    fingerprint: str,
    rule_code: str,
    title: str,
    description: str,
    severity: str,
    evidence: dict,
    invoice_line_id: int | None = None,
    expected_quantity: Decimal | None = None,
    actual_quantity: Decimal | None = None,
    expected_unit_price: Decimal | None = None,
    actual_unit_price: Decimal | None = None,
    variance_amount: Decimal | None = None,
) -> InvoiceException:
    """
    Create or update a matching exception.

    Existing exceptions are reused to prevent duplicates.
    Resolved, waived, or dismissed exceptions are reopened
    if the same discrepancy appears again.
    """

    exception = existing_exceptions.get(fingerprint)

    if exception is None:
        exception = InvoiceException(
            invoice_id=invoice.id,
            fingerprint=fingerprint,
        )

        db.add(exception)
        existing_exceptions[fingerprint] = exception

    
    seen_fingerprints.add(fingerprint)

    
    if exception.status in ("resolved", "waived", "dismissed"):
        exception.status = "open"
        exception.resolved_at = None

    
    exception.invoice_line_id = invoice_line_id
    exception.rule_code = rule_code
    exception.title = title
    exception.description = description
    exception.severity = severity

    exception.expected_quantity = expected_quantity
    exception.actual_quantity = actual_quantity

    exception.expected_unit_price = expected_unit_price
    exception.actual_unit_price = actual_unit_price

    exception.variance_amount = variance_amount
    exception.currency_code = invoice.currency_code
    exception.evidence = evidence

    return exception


def match_invoice(
    db: Session,
    invoice_id: int,
) -> list[InvoiceException]:
    """
    Perform three-way matching for an invoice.

    Checks:
    1. Missing Purchase Order line references.
    2. Invalid Purchase Order line references.
    3. Invoice quantity against accepted quantity.
    4. Cumulative invoiced quantity against ordered quantity.
    5. Invoice unit price against Purchase Order unit price.

    Only accepted quantities from posted Goods Receipts count.
    """

    
    invoice = matching_repository.get_invoice_for_matching(
        db,
        invoice_id,
    )

    if invoice is None:
        raise ValueError("Invoice not found.")

    if invoice.status == "rejected":
        raise ValueError("Rejected invoices cannot be matched.")

    

    existing_exceptions = {
        exception.fingerprint: exception
        for exception in (
            matching_repository.get_matching_exceptions_for_invoice(
                db,
                invoice_id,
            )
        )
    }

    
    seen_fingerprints: set[str] = set()


    grouped_lines = {}

    
    for invoice_line in invoice.lines:

        po_line = invoice_line.purchase_order_line

        
        if invoice_line.purchase_order_line_id is None:

            fingerprint = (
                f"MATCH_MISSING_PO_LINE:{invoice_line.id}"
            )

            save_matching_exception(
                db=db,
                existing_exceptions=existing_exceptions,
                seen_fingerprints=seen_fingerprints,
                invoice=invoice,
                fingerprint=fingerprint,
                rule_code="MATCH_MISSING_PO_LINE",
                title="Invoice line has no Purchase Order reference",
                description=(
                    f"Invoice line {invoice_line.line_number} "
                    "is not linked to a Purchase Order line. "
                    "Its quantity and price cannot be verified."
                ),
                severity="high",
                invoice_line_id=invoice_line.id,
                actual_quantity=invoice_line.quantity,
                actual_unit_price=invoice_line.unit_price,
                evidence={
                    "invoice_line_id": invoice_line.id,
                    "item_code": invoice_line.item_code,
                },
            )

            continue

        
        if (
            po_line is None
            or po_line.purchase_order_id != invoice.purchase_order_id
        ):

            fingerprint = (
                f"MATCH_INVALID_PO_LINE:{invoice_line.id}"
            )

            save_matching_exception(
                db=db,
                existing_exceptions=existing_exceptions,
                seen_fingerprints=seen_fingerprints,
                invoice=invoice,
                fingerprint=fingerprint,
                rule_code="MATCH_INVALID_PO_LINE",
                title="Invalid Purchase Order line reference",
                description=(
                    f"Invoice line {invoice_line.line_number} "
                    "does not reference a valid line belonging "
                    "to this invoice's Purchase Order."
                ),
                severity="high",
                invoice_line_id=invoice_line.id,
                actual_quantity=invoice_line.quantity,
                actual_unit_price=invoice_line.unit_price,
                evidence={
                    "invoice_line_id": invoice_line.id,
                    "purchase_order_line_id": (
                        invoice_line.purchase_order_line_id
                    ),
                },
            )

            continue

        
        grouped_lines.setdefault(
            po_line.id,
            [],
        ).append(invoice_line)

    
    for po_line_id, invoice_lines in grouped_lines.items():

        po_line = invoice_lines[0].purchase_order_line

        
        accepted_quantity = (
            matching_repository.get_accepted_quantity_for_po_line(
                db,
                po_line_id,
            )
        )

        
        total_invoiced_quantity = (
            matching_repository.get_total_invoiced_quantity_for_po_line(
                db,
                po_line_id,
            )
        )

        first_invoice_line = invoice_lines[0]

       

        if total_invoiced_quantity > accepted_quantity:

            variance = money(
                (
                    total_invoiced_quantity - accepted_quantity
                )
                * po_line.unit_price
            )

            fingerprint = (
                f"MATCH_ACCEPTED_QTY:{po_line_id}"
            )

            save_matching_exception(
                db=db,
                existing_exceptions=existing_exceptions,
                seen_fingerprints=seen_fingerprints,
                invoice=invoice,
                fingerprint=fingerprint,
                rule_code="MATCH_ACCEPTED_QTY",
                title="Invoice quantity exceeds accepted quantity",
                description=(
                    f"Total invoiced quantity is "
                    f"{total_invoiced_quantity}, but only "
                    f"{accepted_quantity} units have been accepted "
                    "through posted Goods Receipts."
                ),
                severity="high",
                invoice_line_id=first_invoice_line.id,
                expected_quantity=accepted_quantity,
                actual_quantity=total_invoiced_quantity,
                variance_amount=variance,
                evidence={
                    "purchase_order_line_id": po_line_id,
                    "ordered_quantity": str(
                        po_line.ordered_quantity
                    ),
                    "accepted_quantity": str(
                        accepted_quantity
                    ),
                    "total_invoiced_quantity": str(
                        total_invoiced_quantity
                    ),
                },
            )

        
        if total_invoiced_quantity > po_line.ordered_quantity:

            variance = money(
                (
                    total_invoiced_quantity
                    - po_line.ordered_quantity
                )
                * po_line.unit_price
            )

            fingerprint = (
                f"MATCH_ORDERED_QTY:{po_line_id}"
            )

            save_matching_exception(
                db=db,
                existing_exceptions=existing_exceptions,
                seen_fingerprints=seen_fingerprints,
                invoice=invoice,
                fingerprint=fingerprint,
                rule_code="MATCH_ORDERED_QTY",
                title="Invoiced quantity exceeds ordered quantity",
                description=(
                    f"Total invoiced quantity is "
                    f"{total_invoiced_quantity}, exceeding the "
                    f"Purchase Order quantity of "
                    f"{po_line.ordered_quantity}."
                ),
                severity="high",
                invoice_line_id=first_invoice_line.id,
                expected_quantity=po_line.ordered_quantity,
                actual_quantity=total_invoiced_quantity,
                variance_amount=variance,
                evidence={
                    "purchase_order_line_id": po_line_id,
                    "ordered_quantity": str(
                        po_line.ordered_quantity
                    ),
                    "total_invoiced_quantity": str(
                        total_invoiced_quantity
                    ),
                },
            )

        

        for invoice_line in invoice_lines:

            if invoice_line.unit_price != po_line.unit_price:

                variance = money(
                    (
                        invoice_line.unit_price
                        - po_line.unit_price
                    )
                    * invoice_line.quantity
                )

                fingerprint = (
                    f"MATCH_UNIT_PRICE:{invoice_line.id}"
                )

                save_matching_exception(
                    db=db,
                    existing_exceptions=existing_exceptions,
                    seen_fingerprints=seen_fingerprints,
                    invoice=invoice,
                    fingerprint=fingerprint,
                    rule_code="MATCH_UNIT_PRICE",
                    title="Invoice unit price differs from PO price",
                    description=(
                        f"Invoice line {invoice_line.line_number} "
                        f"has a unit price of "
                        f"{invoice_line.unit_price}, while the "
                        f"Purchase Order specifies "
                        f"{po_line.unit_price}."
                    ),
                    severity="medium",
                    invoice_line_id=invoice_line.id,
                    expected_unit_price=po_line.unit_price,
                    actual_unit_price=invoice_line.unit_price,
                    variance_amount=variance,
                    evidence={
                        "purchase_order_line_id": po_line_id,
                        "invoice_line_id": invoice_line.id,
                        "po_unit_price": str(
                            po_line.unit_price
                        ),
                        "invoice_unit_price": str(
                            invoice_line.unit_price
                        ),
                        "invoice_quantity": str(
                            invoice_line.quantity
                        ),
                    },
                )

    

    active_statuses = {
        "open",
        "in_review",
        "waiting_for_information",
    }

    now = datetime.now(timezone.utc)

    for fingerprint, exception in existing_exceptions.items():

        if (
            fingerprint not in seen_fingerprints
            and exception.status in active_statuses
        ):
            exception.status = "resolved"
            exception.resolved_at = now

    
    try:
        db.commit()

    except Exception:
        db.rollback()
        raise

    
    return matching_repository.get_matching_exceptions_for_invoice(
        db,
        invoice_id,
    )