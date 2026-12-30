from decimal import Decimal


def create_test_supplier(
    client,
    supplier_code="PO-TEST-SUP",
):
    """Create a supplier for Purchase Order tests."""

    response = client.post(
        "/api/v1/suppliers/",
        json={
            "supplier_code": supplier_code,
            "name": "Purchase Order Test Supplier",
        },
    )

    assert response.status_code == 201

    return response.json()


def test_create_purchase_order_success(client):
    supplier = create_test_supplier(client)

    response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": supplier["id"],
            "po_number": "PO-TEST-001",
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Test Product",
                    "ordered_quantity": "5",
                    "unit_price": "100.0000",
                },
                {
                    "item_code": "ITEM-002",
                    "description": "Another Test Product",
                    "ordered_quantity": "10",
                    "unit_price": "25.0000",
                },
            ],
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["supplier_id"] == supplier["id"]
    assert data["po_number"] == "PO-TEST-001"
    assert data["currency_code"] == "USD"
    assert data["status"] == "draft"
    assert data["import_batch_id"] is None

    assert len(data["lines"]) == 2

    first_line = data["lines"][0]

    assert first_line["line_number"] == 1
    assert first_line["item_code"] == "ITEM-001"
    assert Decimal(first_line["ordered_quantity"]) == Decimal("5")
    assert Decimal(first_line["unit_price"]) == Decimal("100.0000")

    second_line = data["lines"][1]

    assert second_line["line_number"] == 2
    assert second_line["item_code"] == "ITEM-002"
    assert Decimal(second_line["ordered_quantity"]) == Decimal("10")
    assert Decimal(second_line["unit_price"]) == Decimal("25.0000")


def test_duplicate_purchase_order_number(client):
    supplier = create_test_supplier(client)

    payload = {
        "supplier_id": supplier["id"],
        "po_number": "PO-DUPLICATE-001",
        "currency_code": "USD",
        "lines": [
            {
                "item_code": "ITEM-001",
                "description": "Test Product",
                "ordered_quantity": "5",
                "unit_price": "100.0000",
            }
        ],
    }

    first_response = client.post(
        "/api/v1/purchase-orders/",
        json=payload,
    )

    second_response = client.post(
        "/api/v1/purchase-orders/",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_nonexistent_supplier(client):
    response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": 999999,
            "po_number": "PO-INVALID-001",
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Test Product",
                    "ordered_quantity": "5",
                    "unit_price": "100.0000",
                }
            ],
        },
    )

    assert response.status_code == 404