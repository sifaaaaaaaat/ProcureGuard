from datetime import date


def create_exception_test_data(client):
    """Create an invoice with one active matching exception."""

    supplier_response = client.post(
        "/api/v1/suppliers/",
        json={
            "supplier_code": "EXC-TEST-SUP",
            "name": "Exception Test Supplier",
        },
    )

    assert supplier_response.status_code == 201
    supplier_id = supplier_response.json()["id"]

    po_response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": supplier_id,
            "po_number": "EXC-TEST-PO",
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Exception Test Item",
                    "ordered_quantity": "10",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert po_response.status_code == 201
    order = po_response.json()

    gr_response = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": order["id"],
            "receipt_number": "EXC-TEST-GR",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "quantity_received": "5",
                }
            ],
        },
    )

    assert gr_response.status_code == 201
    receipt = gr_response.json()

    inspection_response = client.patch(
        f"/api/v1/goods-receipts/{receipt['id']}/inspection",
        json={
            "lines": [
                {
                    "goods_receipt_line_id": receipt["lines"][0]["id"],
                    "quantity_accepted": "5",
                    "quantity_rejected": "0",
                }
            ],
        },
    )

    assert inspection_response.status_code == 200

    posting_response = client.post(
        f"/api/v1/goods-receipts/{receipt['id']}/post"
    )

    assert posting_response.status_code == 200

    invoice_response = client.post(
        "/api/v1/invoices/",
        json={
            "supplier_id": supplier_id,
            "purchase_order_id": order["id"],
            "invoice_number": "EXC-TEST-INV",
            "invoice_date": date.today().isoformat(),
            "currency_code": "USD",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "item_code": "ITEM-001",
                    "description": "Exception Test Item",
                    "quantity": "6",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert invoice_response.status_code == 201
    invoice = invoice_response.json()

    matching_response = client.post(
        f"/api/v1/invoices/{invoice['id']}/match"
    )

    assert matching_response.status_code == 200
    assert matching_response.json()["exception_count"] == 1

    exception = matching_response.json()["exceptions"][0]

    return exception


# --------------------------------------------------
# TEST 1: LIST EXCEPTIONS
# --------------------------------------------------

def test_list_invoice_exceptions(client):
    create_exception_test_data(client)

    response = client.get("/api/v1/invoice-exceptions/")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["rule_code"] == "MATCH_ACCEPTED_QTY"


# --------------------------------------------------
# TEST 2: FILTER BY STATUS
# --------------------------------------------------

def test_filter_invoice_exceptions_by_status(client):
    create_exception_test_data(client)

    response = client.get(
        "/api/v1/invoice-exceptions/?status=open"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["status"] == "open"

    resolved_response = client.get(
        "/api/v1/invoice-exceptions/?status=resolved"
    )

    assert resolved_response.status_code == 200
    assert resolved_response.json() == []


# --------------------------------------------------
# TEST 3: FILTER BY SEVERITY
# --------------------------------------------------

def test_filter_invoice_exceptions_by_severity(client):
    create_exception_test_data(client)

    response = client.get(
        "/api/v1/invoice-exceptions/?severity=high"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["severity"] == "high"

    low_response = client.get(
        "/api/v1/invoice-exceptions/?severity=low"
    )

    assert low_response.status_code == 200
    assert low_response.json() == []


# --------------------------------------------------
# TEST 4: GET EXCEPTION DETAILS
# --------------------------------------------------

def test_get_invoice_exception_by_id(client):
    exception = create_exception_test_data(client)

    response = client.get(
        f"/api/v1/invoice-exceptions/{exception['id']}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == exception["id"]
    assert data["rule_code"] == "MATCH_ACCEPTED_QTY"
    assert data["status"] == "open"
    assert data["severity"] == "high"


# --------------------------------------------------
# TEST 5: NONEXISTENT EXCEPTION
# --------------------------------------------------

def test_get_nonexistent_invoice_exception(client):
    response = client.get(
        "/api/v1/invoice-exceptions/2147483647"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Invoice exception not found."
    )

    