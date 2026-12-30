from datetime import date

from sqlalchemy import text


def create_queue_policy(db_connection):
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
                'QUEUE-TEST-POLICY',
                'Approval queue test policy',
                0.00,
                'USD',
                'department_manager',
                TRUE
            )
            RETURNING id
            """
        )
    )

    return result.scalar_one()


def create_pending_approval(client, suffix):
    # Supplier
    supplier_response = client.post(
        "/api/v1/suppliers/",
        json={
            "supplier_code": f"QUEUE-SUP-{suffix}",
            "name": f"Queue Test Supplier {suffix}",
        },
    )

    assert supplier_response.status_code == 201
    supplier_id = supplier_response.json()["id"]

    # Purchase Order
    po_response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": supplier_id,
            "po_number": f"QUEUE-PO-{suffix}",
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Queue Test Item",
                    "ordered_quantity": "10",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert po_response.status_code == 201
    order = po_response.json()

    # Goods Receipt
    gr_response = client.post(
        "/api/v1/goods-receipts/",
        json={
            "purchase_order_id": order["id"],
            "receipt_number": f"QUEUE-GR-{suffix}",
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

    # Inspection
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

    # Post receipt
    posting_response = client.post(
        f"/api/v1/goods-receipts/{receipt['id']}/post"
    )

    assert posting_response.status_code == 200

    # Invoice
    invoice_response = client.post(
        "/api/v1/invoices/",
        json={
            "supplier_id": supplier_id,
            "purchase_order_id": order["id"],
            "invoice_number": f"QUEUE-INV-{suffix}",
            "invoice_date": date.today().isoformat(),
            "currency_code": "USD",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "item_code": "ITEM-001",
                    "description": "Queue Test Item",
                    "quantity": "2",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert invoice_response.status_code == 201
    invoice = invoice_response.json()

    # Request approval
    approval_response = client.post(
        f"/api/v1/invoices/{invoice['id']}/request-approval"
    )

    assert approval_response.status_code == 200

    return approval_response.json()


# --------------------------------------------------
# TEST 1: LIST PENDING APPROVALS
# --------------------------------------------------

def test_list_pending_approvals(client, db_connection):
    create_queue_policy(db_connection)

    approval = create_pending_approval(client, "001")

    response = client.get("/api/v1/approvals/pending")

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 1
    assert len(data["approvals"]) == 1

    item = data["approvals"][0]

    assert item["approval_id"] == approval["id"]
    assert item["status"] == "pending"
    assert item["supplier_name"] == "Queue Test Supplier 001"
    assert item["policy_name"] == "QUEUE-TEST-POLICY"
    assert item["required_role"] == "department_manager"


# --------------------------------------------------
# TEST 2: COMPLETED APPROVALS ARE EXCLUDED
# --------------------------------------------------

def test_completed_approvals_are_excluded(
    client,
    db_connection,
):
    create_queue_policy(db_connection)

    completed = create_pending_approval(client, "002")
    pending = create_pending_approval(client, "003")

    # Create a reviewer for the completed approval.
    reviewer_id = db_connection.execute(
        text(
            """
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                role,
                is_active
            )
            VALUES (
                'Queue Test Reviewer',
                'queue-reviewer@example.com',
                'test-password-hash',
                'finance_manager',
                TRUE
            )
            RETURNING id
            """
        )
    ).scalar_one()

    # Complete the first approval.
    db_connection.execute(
        text(
            """
            UPDATE invoice_approvals
            SET
                status = 'approved',
                reviewer_id = :reviewer_id,
                decided_at = NOW()
            WHERE id = :approval_id
            """
        ),
        {
            "reviewer_id": reviewer_id,
            "approval_id": completed["id"],
        },
    )

    response = client.get("/api/v1/approvals/pending")

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 1
    assert len(data["approvals"]) == 1
    assert data["approvals"][0]["approval_id"] == pending["id"]
    assert data["approvals"][0]["status"] == "pending"


# --------------------------------------------------
# TEST 3: APPROVAL QUEUE PAGINATION
# --------------------------------------------------

def test_pending_approvals_pagination(client, db_connection):
    create_queue_policy(db_connection)

    create_pending_approval(client, "004")
    create_pending_approval(client, "005")
    create_pending_approval(client, "006")

    first_page = client.get(
        "/api/v1/approvals/pending?limit=2&offset=0"
    )

    second_page = client.get(
        "/api/v1/approvals/pending?limit=2&offset=2"
    )

    assert first_page.status_code == 200
    assert second_page.status_code == 200

    first_data = first_page.json()
    second_data = second_page.json()

    assert first_data["count"] == 2
    assert second_data["count"] == 1

    first_ids = {
        item["approval_id"]
        for item in first_data["approvals"]
    }

    second_ids = {
        item["approval_id"]
        for item in second_data["approvals"]
    }

    assert first_ids.isdisjoint(second_ids)


    