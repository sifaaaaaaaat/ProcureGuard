from datetime import date

from sqlalchemy import text


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------

def create_matching_supplier(client):
    response = client.post(
        "/api/v1/suppliers/",
        json={
            "supplier_code": "MATCH-TEST-SUP",
            "name": "Invoice Matching Test Supplier",
        },
    )

    assert response.status_code == 201
    return response.json()["id"]


def create_matching_purchase_order(
    client,
    supplier_id,
    ordered_quantity="10",
    unit_price="750.0000",
):
    response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": supplier_id,
            "po_number": "MATCH-TEST-PO",
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Matching Test Laptop",
                    "ordered_quantity": ordered_quantity,
                    "unit_price": unit_price,
                }
            ],
        },
    )

    assert response.status_code == 201
    return response.json()


def create_matching_goods_receipt(
    client,
    order,
    quantity_received="5",
    quantity_accepted="5",
    quantity_rejected="0",
    post_receipt=True,
    receipt_number="MATCH-TEST-GR",
):
    response = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": order["id"],
            "receipt_number": receipt_number,
            "notes": "Invoice matching test receipt",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "quantity_received": quantity_received,
                }
            ],
        },
    )

    assert response.status_code == 201

    receipt = response.json()

    inspection_response = client.patch(
        f"/api/v1/goods-receipts/{receipt['id']}/inspection",
        json={
            "lines": [
                {
                    "goods_receipt_line_id": receipt["lines"][0]["id"],
                    "quantity_accepted": quantity_accepted,
                    "quantity_rejected": quantity_rejected,
                }
            ]
        },
    )

    assert inspection_response.status_code == 200

    if post_receipt:
        posting_response = client.post(
            f"/api/v1/goods-receipts/{receipt['id']}/post"
        )

        assert posting_response.status_code == 200

    return receipt


def create_matching_invoice(
    client,
    supplier_id,
    order,
    invoice_number,
    quantity="2",
    unit_price="750.0000",
    link_po_line=True,
):
    invoice_line = {
        "item_code": "ITEM-001",
        "description": "Matching Test Laptop",
        "quantity": quantity,
        "unit_price": unit_price,
    }

    if link_po_line:
        invoice_line["purchase_order_line_id"] = (
            order["lines"][0]["id"]
        )

    response = client.post(
        "/api/v1/invoices/",
        json={
            "supplier_id": supplier_id,
            "purchase_order_id": order["id"],
            "invoice_number": invoice_number,
            "invoice_date": date.today().isoformat(),
            "currency_code": "USD",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "lines": [invoice_line],
        },
    )

    assert response.status_code == 201
    return response.json()


def run_matching(client, invoice_id):
    response = client.post(
        f"/api/v1/invoices/{invoice_id}/match"
    )

    assert response.status_code == 200
    return response.json()


# --------------------------------------------------
# BASIC THREE-WAY MATCHING TESTS
# --------------------------------------------------

def test_successful_three_way_match(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-CLEAN-001",
        quantity="2",
    )

    result = run_matching(client, invoice["id"])

    assert result["invoice_id"] == invoice["id"]
    assert result["has_exceptions"] is False
    assert result["exception_count"] == 0


def test_invoice_quantity_exceeds_accepted_quantity(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-ACCEPTED-001",
        quantity="6",
    )

    result = run_matching(client, invoice["id"])

    assert result["has_exceptions"] is True

    rules = {
        exception["rule_code"]
        for exception in result["exceptions"]
    }

    assert "MATCH_ACCEPTED_QTY" in rules
    assert "MATCH_ORDERED_QTY" not in rules

    exception = next(
        item
        for item in result["exceptions"]
        if item["rule_code"] == "MATCH_ACCEPTED_QTY"
    )

    assert exception["expected_quantity"] == "5.000"
    assert exception["actual_quantity"] == "6.000"


def test_invoice_quantity_exceeds_ordered_quantity(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
        ordered_quantity="10",
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="10",
        quantity_accepted="10",
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-ORDERED-001",
        quantity="11",
    )

    result = run_matching(client, invoice["id"])

    rules = {
        exception["rule_code"]
        for exception in result["exceptions"]
    }

    assert "MATCH_ACCEPTED_QTY" in rules
    assert "MATCH_ORDERED_QTY" in rules


def test_invoice_unit_price_mismatch(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
        unit_price="750.0000",
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-PRICE-001",
        quantity="2",
        unit_price="800.0000",
    )

    result = run_matching(client, invoice["id"])

    rules = {
        exception["rule_code"]
        for exception in result["exceptions"]
    }

    assert "MATCH_UNIT_PRICE" in rules

    exception = next(
        item
        for item in result["exceptions"]
        if item["rule_code"] == "MATCH_UNIT_PRICE"
    )

    assert exception["expected_unit_price"] == "750.0000"
    assert exception["actual_unit_price"] == "800.0000"
    assert exception["variance_amount"] == "100.00"


def test_invoice_line_without_purchase_order_reference(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-MISSING-001",
        quantity="1",
        link_po_line=False,
    )

    result = run_matching(client, invoice["id"])

    assert result["has_exceptions"] is True

    rules = {
        exception["rule_code"]
        for exception in result["exceptions"]
    }

    assert "MATCH_MISSING_PO_LINE" in rules


def test_draft_goods_receipt_is_excluded_from_matching(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
        post_receipt=False,
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-DRAFT-GR-001",
        quantity="1",
    )

    result = run_matching(client, invoice["id"])

    exception = next(
        item
        for item in result["exceptions"]
        if item["rule_code"] == "MATCH_ACCEPTED_QTY"
    )

    assert exception["expected_quantity"] == "0.000"
    assert exception["actual_quantity"] == "1.000"


def test_matching_checks_cumulative_invoiced_quantity(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-CUMULATIVE-001",
        quantity="4",
    )

    second_invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-CUMULATIVE-002",
        quantity="2",
    )

    result = run_matching(client, second_invoice["id"])

    exception = next(
        item
        for item in result["exceptions"]
        if item["rule_code"] == "MATCH_ACCEPTED_QTY"
    )

    assert exception["expected_quantity"] == "5.000"
    assert exception["actual_quantity"] == "6.000"


def test_repeated_matching_does_not_create_duplicate_exceptions(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        invoice_number="MATCH-IDEMPOTENT-001",
        quantity="6",
    )

    first_result = run_matching(
        client,
        invoice["id"],
    )

    second_result = run_matching(
        client,
        invoice["id"],
    )

    assert first_result["exception_count"] == 1
    assert second_result["exception_count"] == 1

    first_ids = {
        exception["id"]
        for exception in first_result["exceptions"]
    }

    second_ids = {
        exception["id"]
        for exception in second_result["exceptions"]
    }

    assert first_ids == second_ids


# --------------------------------------------------
# EXCEPTION LIFECYCLE TESTS
# --------------------------------------------------

def test_matching_exception_resolves_after_correction(client):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        "MATCH-RESOLVE-001",
        quantity="6",
    )

    first_result = run_matching(client, invoice["id"])

    assert first_result["exception_count"] == 1

    original_exception = first_result["exceptions"][0]
    original_id = original_exception["id"]

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="1",
        quantity_accepted="1",
        receipt_number="MATCH-TEST-GR-002",
    )

    second_result = run_matching(client, invoice["id"])

    exception = next(
        item
        for item in second_result["exceptions"]
        if item["id"] == original_id
    )

    assert exception["status"] == "resolved"
    assert second_result["has_exceptions"] is False
    assert second_result["exception_count"] == 0
    assert second_result["total_exception_count"] == 1


def test_matching_exception_reopens_when_discrepancy_returns(
    client,
    db_connection,
):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        "MATCH-REOPEN-001",
        quantity="6",
    )

    first_result = run_matching(client, invoice["id"])

    original_exception = first_result["exceptions"][0]
    original_id = original_exception["id"]

    assert original_exception["status"] == "open"

    second_receipt = create_matching_goods_receipt(
        client,
        order,
        quantity_received="1",
        quantity_accepted="1",
        receipt_number="MATCH-REOPEN-GR-002",
    )

    resolved_result = run_matching(client, invoice["id"])

    resolved_exception = next(
        item
        for item in resolved_result["exceptions"]
        if item["id"] == original_id
    )

    assert resolved_exception["status"] == "resolved"

    db_connection.execute(
        text(
            """
            UPDATE goods_receipts
            SET status = 'cancelled'
            WHERE id = :receipt_id
            """
        ),
        {"receipt_id": second_receipt["id"]},
    )

    reopened_result = run_matching(client, invoice["id"])

    reopened_exception = next(
        item
        for item in reopened_result["exceptions"]
        if item["id"] == original_id
    )

    assert reopened_exception["status"] == "open"
    assert reopened_exception["id"] == original_id
    assert reopened_result["has_exceptions"] is True


# --------------------------------------------------
# GOODS RECEIPT STATUS TESTS
# --------------------------------------------------

def test_cancelled_goods_receipt_is_excluded_from_matching(
    client,
    db_connection,
):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    receipt = create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    db_connection.execute(
        text(
            """
            UPDATE goods_receipts
            SET status = 'cancelled'
            WHERE id = :receipt_id
            """
        ),
        {"receipt_id": receipt["id"]},
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        "MATCH-CANCELLED-GR-001",
        quantity="1",
    )

    result = run_matching(client, invoice["id"])

    exception = next(
        item
        for item in result["exceptions"]
        if item["rule_code"] == "MATCH_ACCEPTED_QTY"
    )

    assert exception["expected_quantity"] == "0.000"
    assert exception["actual_quantity"] == "1.000"


# --------------------------------------------------
# REJECTED INVOICE TESTS
# --------------------------------------------------

def test_rejected_invoice_is_excluded_from_cumulative_quantity(
    client,
    db_connection,
):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    create_matching_goods_receipt(
        client,
        order,
        quantity_received="5",
        quantity_accepted="5",
    )

    rejected_invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        "MATCH-REJECTED-001",
        quantity="6",
    )

    db_connection.execute(
        text(
            """
            UPDATE invoices
            SET status = 'rejected'
            WHERE id = :invoice_id
            """
        ),
        {"invoice_id": rejected_invoice["id"]},
    )

    valid_invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        "MATCH-VALID-AFTER-REJECTED-001",
        quantity="1",
    )

    result = run_matching(client, valid_invoice["id"])

    assert result["has_exceptions"] is False
    assert result["exception_count"] == 0


def test_rejected_invoice_cannot_be_matched(
    client,
    db_connection,
):
    supplier_id = create_matching_supplier(client)

    order = create_matching_purchase_order(
        client,
        supplier_id,
    )

    invoice = create_matching_invoice(
        client,
        supplier_id,
        order,
        "MATCH-REJECTED-002",
        quantity="1",
    )

    db_connection.execute(
        text(
            """
            UPDATE invoices
            SET status = 'rejected'
            WHERE id = :invoice_id
            """
        ),
        {"invoice_id": invoice["id"]},
    )

    response = client.post(
        f"/api/v1/invoices/{invoice['id']}/match"
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Rejected invoices cannot be matched."
    )