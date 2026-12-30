def create_test_purchase_order(
    client,
    supplier_code="GR-TEST-SUP",
    po_number="GR-TEST-PO",
    quantity="5",
):
    """Create a supplier and purchase order for Goods Receipt tests."""

    supplier_response = client.post(
        "/api/v1/suppliers/",
        json={
            "supplier_code": supplier_code,
            "name": "Goods Receipt Test Supplier",
        },
    )

    assert supplier_response.status_code == 201

    supplier_id = supplier_response.json()["id"]

    po_response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": supplier_id,
            "po_number": po_number,
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Test Item",
                    "ordered_quantity": quantity,
                    "unit_price": "100.0000",
                }
            ],
        },
    )

    assert po_response.status_code == 201

    return po_response.json()


def create_test_goods_receipt(
    client,
    receipt_number="GR-LIFE-001",
):
    """Create a draft Goods Receipt for lifecycle tests."""

    order = create_test_purchase_order(
        client,
        supplier_code="GR-LIFE-SUP",
        po_number="GR-LIFE-PO",
    )

    response = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": order["id"],
            "receipt_number": receipt_number,
            "notes": "Goods Receipt lifecycle test",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "quantity_received": "5",
                }
            ],
        },
    )

    assert response.status_code == 201

    return response.json()


# --------------------------------------------------
# GOODS RECEIPT CREATION TESTS
# --------------------------------------------------

def test_create_goods_receipt(client):
    order = create_test_purchase_order(client)

    response = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": order["id"],
            "receipt_number": "GR-001",
            "notes": "First delivery",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "quantity_received": "3",
                }
            ],
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["receipt_number"] == "GR-001"
    assert data["purchase_order_id"] == order["id"]
    assert data["import_batch_id"] is None
    assert data["status"] == "draft"

    assert len(data["lines"]) == 1
    assert data["lines"][0]["line_number"] == 1
    assert data["lines"][0]["quantity_received"] == "3.000"
    assert data["lines"][0]["quantity_pending_inspection"] == "3.000"


def test_duplicate_goods_receipt_number(client):
    order = create_test_purchase_order(client)

    payload = {
        "purchase_order_id": order["id"],
        "receipt_number": "GR-DUP-001",
        "lines": [
            {
                "purchase_order_line_id": order["lines"][0]["id"],
                "quantity_received": "2",
            }
        ],
    }

    first = client.post(
        "/api/v1/goods-receipts/",
        json=payload,
    )

    second = client.post(
        "/api/v1/goods-receipts/",
        json=payload,
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_nonexistent_purchase_order(client):
    response = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": 999999,
            "receipt_number": "GR-INVALID",
            "lines": [
                {
                    "purchase_order_line_id": 1,
                    "quantity_received": "2",
                }
            ],
        },
    )

    assert response.status_code == 404


def test_purchase_order_line_from_another_order(client):
    first_order = create_test_purchase_order(
        client,
        supplier_code="GR-SUP-001",
        po_number="GR-PO-001",
    )

    second_order = create_test_purchase_order(
        client,
        supplier_code="GR-SUP-002",
        po_number="GR-PO-002",
    )

    response = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": second_order["id"],
            "receipt_number": "GR-WRONG-LINE",
            "lines": [
                {
                    "purchase_order_line_id": first_order["lines"][0]["id"],
                    "quantity_received": "2",
                }
            ],
        },
    )

    assert response.status_code == 409


def test_cannot_receive_more_than_ordered_quantity(client):
    order = create_test_purchase_order(
        client,
        quantity="5",
    )

    line_id = order["lines"][0]["id"]

    first_receipt = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": order["id"],
            "receipt_number": "GR-PART-001",
            "lines": [
                {
                    "purchase_order_line_id": line_id,
                    "quantity_received": "4",
                }
            ],
        },
    )

    assert first_receipt.status_code == 201

    second_receipt = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": order["id"],
            "receipt_number": "GR-PART-002",
            "lines": [
                {
                    "purchase_order_line_id": line_id,
                    "quantity_received": "2",
                }
            ],
        },
    )

    assert second_receipt.status_code == 409
    assert "Remaining: 1.000" in second_receipt.json()["detail"]


# --------------------------------------------------
# GOODS RECEIPT INSPECTION TESTS
# --------------------------------------------------

def test_inspect_goods_receipt(client):
    receipt = create_test_goods_receipt(client)

    line_id = receipt["lines"][0]["id"]

    response = client.patch(
        f"/api/v1/goods-receipts/{receipt['id']}/inspection",
        json={
            "lines": [
                {
                    "goods_receipt_line_id": line_id,
                    "quantity_accepted": "4",
                    "quantity_rejected": "1",
                }
            ]
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "draft"
    assert data["lines"][0]["quantity_accepted"] == "4.000"
    assert data["lines"][0]["quantity_rejected"] == "1.000"
    assert data["lines"][0]["quantity_pending_inspection"] == "0.000"


def test_inspection_cannot_exceed_received_quantity(client):
    receipt = create_test_goods_receipt(client)

    line_id = receipt["lines"][0]["id"]

    response = client.patch(
        f"/api/v1/goods-receipts/{receipt['id']}/inspection",
        json={
            "lines": [
                {
                    "goods_receipt_line_id": line_id,
                    "quantity_accepted": "4",
                    "quantity_rejected": "2",
                }
            ],
        },
    )

    assert response.status_code == 409


# --------------------------------------------------
# GOODS RECEIPT POSTING TESTS
# --------------------------------------------------

def test_cannot_post_goods_receipt_with_pending_inspection(client):
    receipt = create_test_goods_receipt(client)

    line_id = receipt["lines"][0]["id"]

    inspection_response = client.patch(
        f"/api/v1/goods-receipts/{receipt['id']}/inspection",
        json={
            "lines": [
                {
                    "goods_receipt_line_id": line_id,
                    "quantity_accepted": "3",
                    "quantity_rejected": "1",
                }
            ],
        },
    )

    assert inspection_response.status_code == 200

    response = client.post(
        f"/api/v1/goods-receipts/{receipt['id']}/post"
    )

    assert response.status_code == 409
    assert "pending inspection" in response.json()["detail"]


def test_post_goods_receipt_after_complete_inspection(client):
    receipt = create_test_goods_receipt(client)

    line_id = receipt["lines"][0]["id"]

    inspection_response = client.patch(
        f"/api/v1/goods-receipts/{receipt['id']}/inspection",
        json={
            "lines": [
                {
                    "goods_receipt_line_id": line_id,
                    "quantity_accepted": "4",
                    "quantity_rejected": "1",
                }
            ],
        },
    )

    assert inspection_response.status_code == 200

    response = client.post(
        f"/api/v1/goods-receipts/{receipt['id']}/post"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "posted"