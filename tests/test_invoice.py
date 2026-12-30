def create_test_supplier(client, supplier_code):
    response = client.post(
        "/api/v1/suppliers/",
        json={
            "supplier_code": supplier_code,
            "name": "Invoice Test Supplier",
        },
    )

    assert response.status_code == 201
    return response.json()["id"]


def create_test_purchase_order(
    client,
    supplier_id,
    po_number,
    currency="USD",
):
    response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": supplier_id,
            "po_number": po_number,
            "currency_code": currency,
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Test Laptop",
                    "ordered_quantity": "10",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert response.status_code == 201
    return response.json()


def test_create_invoice_success(client):
    supplier_id = create_test_supplier(client, "INV-SUP-001")

    order = create_test_purchase_order(
        client, supplier_id, "INV-PO-001"
    )

    response = client.post(
        "/api/v1/invoices/",
        json={
            "supplier_id": supplier_id,
            "purchase_order_id": order["id"],
            "invoice_number": "INV-001",
            "invoice_date": "2026-12-30",
            "currency_code": "USD",
            "tax_amount": "50.00",
            "shipping_amount": "10.00",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "item_code": "ITEM-001",
                    "description": "Test Laptop",
                    "quantity": "2",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["subtotal"] == "1500.00"
    assert data["tax_amount"] == "50.00"
    assert data["shipping_amount"] == "10.00"
    assert data["total_amount"] == "1560.00"
    assert data["normalized_invoice_number"] == "INV-001"
    assert len(data["lines"]) == 1


def test_duplicate_invoice_number_case_insensitive(client):
    supplier_id = create_test_supplier(client, "INV-SUP-002")

    order = create_test_purchase_order(
        client, supplier_id, "INV-PO-002"
    )

    payload = {
        "supplier_id": supplier_id,
        "purchase_order_id": order["id"],
        "invoice_number": "INV-DUP-001",
        "invoice_date": "2026-12-30",
        "currency_code": "USD",
        "lines": [
            {
                "purchase_order_line_id": order["lines"][0]["id"],
                "item_code": "ITEM-001",
                "description": "Test Laptop",
                "quantity": "1",
                "unit_price": "750.0000",
            }
        ],
    }

    first = client.post("/api/v1/invoices/", json=payload)

    payload["invoice_number"] = "inv-dup-001"

    second = client.post("/api/v1/invoices/", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_invoice_supplier_mismatch(client):
    supplier_one = create_test_supplier(client, "INV-SUP-003")
    supplier_two = create_test_supplier(client, "INV-SUP-004")

    order = create_test_purchase_order(
        client, supplier_one, "INV-PO-003"
    )

    response = client.post(
        "/api/v1/invoices/",
        json={
            "supplier_id": supplier_two,
            "purchase_order_id": order["id"],
            "invoice_number": "INV-MISMATCH-001",
            "invoice_date": "2026-12-30",
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Test Laptop",
                    "quantity": "1",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert response.status_code == 409


def test_invoice_currency_mismatch(client):
    supplier_id = create_test_supplier(client, "INV-SUP-005")

    order = create_test_purchase_order(
        client, supplier_id, "INV-PO-004", currency="USD"
    )

    response = client.post(
        "/api/v1/invoices/",
        json={
            "supplier_id": supplier_id,
            "purchase_order_id": order["id"],
            "invoice_number": "INV-CURRENCY-001",
            "invoice_date": "2026-12-30",
            "currency_code": "EUR",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Test Laptop",
                    "quantity": "1",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert response.status_code == 409


def test_invoice_line_from_another_purchase_order(client):
    supplier_id = create_test_supplier(client, "INV-SUP-006")

    first_order = create_test_purchase_order(
        client, supplier_id, "INV-PO-005"
    )

    second_order = create_test_purchase_order(
        client, supplier_id, "INV-PO-006"
    )

    response = client.post(
        "/api/v1/invoices/",
        json={
            "supplier_id": supplier_id,
            "purchase_order_id": second_order["id"],
            "invoice_number": "INV-WRONG-LINE-001",
            "invoice_date": "2026-12-30",
            "currency_code": "USD",
            "lines": [
                {
                    "purchase_order_line_id": first_order["lines"][0]["id"],
                    "item_code": "ITEM-001",
                    "description": "Test Laptop",
                    "quantity": "1",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert response.status_code == 409


    