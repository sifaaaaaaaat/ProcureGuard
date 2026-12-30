from datetime import date

from sqlalchemy import text


def create_approval_test_data(
    client,
    invoice_number="APPROVAL-INV-001",
    invoice_quantity="2",
):
    # Create supplier.
    supplier_response = client.post(
        "/api/v1/suppliers/",
        json={
            "supplier_code": "APPROVAL-TEST-SUP",
            "name": "Approval Test Supplier",
        },
    )

    assert supplier_response.status_code == 201
    supplier_id = supplier_response.json()["id"]

    # Create purchase order.
    po_response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": supplier_id,
            "po_number": "APPROVAL-TEST-PO",
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Approval Test Item",
                    "ordered_quantity": "10",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert po_response.status_code == 201
    order = po_response.json()

    # Create Goods Receipt.
    gr_response = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": order["id"],
            "receipt_number": "APPROVAL-TEST-GR",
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

    # Inspect received goods.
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

    # Post Goods Receipt.
    posting_response = client.post(
        f"/api/v1/goods-receipts/{receipt['id']}/post"
    )

    assert posting_response.status_code == 200

    # Create invoice.
    invoice_response = client.post(
        "/api/v1/invoices/",
        json={
            "supplier_id": supplier_id,
            "purchase_order_id": order["id"],
            "invoice_number": invoice_number,
            "invoice_date": date.today().isoformat(),
            "currency_code": "USD",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "item_code": "ITEM-001",
                    "description": "Approval Test Item",
                    "quantity": invoice_quantity,
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert invoice_response.status_code == 201

    return invoice_response.json()


def create_approval_policy(
    db_connection,
    name="APPROVAL-TEST-POLICY",
    threshold="0.00",
    required_role="department_manager",
):
    result = db_connection.execute(
        text(
            """
            INSERT INTO approval_policies (
                name,
                description,
                threshold_amount,
                currency_code,
                required_role,
                is_active
            )
            VALUES (
                :name,
                'Approval test policy',
                :threshold,
                'USD',
                :required_role,
                TRUE
            )
            RETURNING id
            """
        ),
        {
            "name": name,
            "threshold": threshold,
            "required_role": required_role,
        },
    )

    return result.scalar_one()


# --------------------------------------------------
# TEST 1: CREATE PENDING APPROVAL
# --------------------------------------------------

def test_create_pending_invoice_approval(client, db_connection):
    invoice = create_approval_test_data(client)

    policy_id = create_approval_policy(db_connection)

    response = client.post(
        f"/api/v1/invoices/{invoice['id']}/request-approval"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["invoice_id"] == invoice["id"]
    assert data["approval_policy_id"] == policy_id
    assert data["status"] == "pending"


# --------------------------------------------------
# TEST 2: SELECT HIGHEST APPLICABLE POLICY
# --------------------------------------------------

def test_select_highest_applicable_approval_policy(
    client,
    db_connection,
):
    invoice = create_approval_test_data(
        client,
        invoice_number="APPROVAL-POLICY-001",
    )

    create_approval_policy(
        db_connection,
        name="APPROVAL-LOW",
        threshold="0.00",
        required_role="department_manager",
    )

    high_policy_id = create_approval_policy(
        db_connection,
        name="APPROVAL-HIGH",
        threshold="1000.00",
        required_role="finance_manager",
    )

    response = client.post(
        f"/api/v1/invoices/{invoice['id']}/request-approval"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["approval_policy_id"] == high_policy_id


# --------------------------------------------------
# TEST 3: BLOCK APPROVAL WITH ACTIVE EXCEPTIONS
# --------------------------------------------------

def test_active_exceptions_block_invoice_approval(
    client,
    db_connection,
):
    invoice = create_approval_test_data(
        client,
        invoice_number="APPROVAL-BLOCK-001",
        invoice_quantity="6",
    )

    create_approval_policy(db_connection)

    response = client.post(
        f"/api/v1/invoices/{invoice['id']}/request-approval"
    )

    assert response.status_code == 409

    assert response.json()["detail"] == (
        "Active invoice exceptions must be resolved before approval."
    )


# --------------------------------------------------
# TEST 4: NO APPLICABLE POLICY
# --------------------------------------------------

def test_invoice_approval_without_policy(client):
    invoice = create_approval_test_data(
        client,
        invoice_number="APPROVAL-NO-POLICY-001",
    )

    response = client.post(
        f"/api/v1/invoices/{invoice['id']}/request-approval"
    )

    assert response.status_code == 409

    assert response.json()["detail"] == (
        "No active approval policy matches this invoice."
    )


# --------------------------------------------------
# TEST 5: REPEATED REQUEST RETURNS EXISTING APPROVAL
# --------------------------------------------------

def test_repeated_approval_request_returns_existing_approval(
    client,
    db_connection,
):
    invoice = create_approval_test_data(
        client,
        invoice_number="APPROVAL-REPEAT-001",
    )

    create_approval_policy(db_connection)

    first_response = client.post(
        f"/api/v1/invoices/{invoice['id']}/request-approval"
    )

    second_response = client.post(
        f"/api/v1/invoices/{invoice['id']}/request-approval"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["id"] == second_data["id"]
    assert first_data["status"] == "pending"
    assert second_data["status"] == "pending"


# --------------------------------------------------
# TEST 6: NONEXISTENT INVOICE
# --------------------------------------------------

def test_request_approval_for_nonexistent_invoice(client):
    response = client.post(
        "/api/v1/invoices/999999/request-approval"
    )

    assert response.status_code == 404








    