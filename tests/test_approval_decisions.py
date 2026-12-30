from datetime import date

from sqlalchemy import text


def create_approval_decision_context(
    client,
    db_connection,
    suffix="001",
    reviewer_role="finance_manager",
    reviewer_active=True,
):
    
    policy_id = db_connection.execute(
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
                'Decision test policy',
                0.00,
                'USD',
                'finance_manager',
                TRUE
            )
            RETURNING id
            """
        ),
        {"name": f"DECISION-POLICY-{suffix}"},
    ).scalar_one()

   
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
                :name,
                :email,
                'test-password-hash',
                :role,
                :active
            )
            RETURNING id
            """
        ),
        {
            "name": f"Decision Reviewer {suffix}",
            "email": f"decision-reviewer-{suffix}@example.com",
            "role": reviewer_role,
            "active": reviewer_active,
        },
    ).scalar_one()

    
    supplier_response = client.post(
        "/api/v1/suppliers/",
        json={
            "supplier_code": f"DEC-SUP-{suffix}",
            "name": "Decision Test Supplier",
        },
    )

    assert supplier_response.status_code == 201
    supplier_id = supplier_response.json()["id"]

   
    po_response = client.post(
        "/api/v1/purchase-orders/",
        json={
            "supplier_id": supplier_id,
            "po_number": f"DEC-PO-{suffix}",
            "currency_code": "USD",
            "lines": [
                {
                    "item_code": "ITEM-001",
                    "description": "Decision Test Item",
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
            "receipt_number": f"DEC-GR-{suffix}",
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
            "invoice_number": f"DEC-INV-{suffix}",
            "invoice_date": date.today().isoformat(),
            "currency_code": "USD",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "lines": [
                {
                    "purchase_order_line_id": order["lines"][0]["id"],
                    "item_code": "ITEM-001",
                    "description": "Decision Test Item",
                    "quantity": "2",
                    "unit_price": "750.0000",
                }
            ],
        },
    )

    assert invoice_response.status_code == 201
    invoice = invoice_response.json()

    
    approval_response = client.post(
        f"/api/v1/invoices/{invoice['id']}/request-approval"
    )

    assert approval_response.status_code == 200

    return {
        "invoice_id": invoice["id"],
        "approval_id": approval_response.json()["id"],
        "policy_id": policy_id,
        "reviewer_id": reviewer_id,
    }




def test_approve_invoice(client, db_connection):
    context = create_approval_decision_context(
        client,
        db_connection,
        suffix="101",
    )

    response = client.post(
        f"/api/v1/approvals/{context['approval_id']}/approve",
        json={
            "reviewer_id": context["reviewer_id"],
            "note": "Invoice verified and approved.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "approved"
    assert data["reviewer_id"] == context["reviewer_id"]
    assert data["note"] == "Invoice verified and approved."
    assert data["decided_at"] is not None

    invoice_status = db_connection.execute(
        text(
            "SELECT status FROM invoices WHERE id = :invoice_id"
        ),
        {"invoice_id": context["invoice_id"]},
    ).scalar_one()

    assert invoice_status == "approved"




def test_reject_invoice(client, db_connection):
    context = create_approval_decision_context(
        client,
        db_connection,
        suffix="102",
    )

    response = client.post(
        f"/api/v1/approvals/{context['approval_id']}/reject",
        json={
            "reviewer_id": context["reviewer_id"],
            "note": "Supporting documentation is insufficient.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "rejected"
    assert data["reviewer_id"] == context["reviewer_id"]
    assert data["decided_at"] is not None

    invoice_status = db_connection.execute(
        text(
            "SELECT status FROM invoices WHERE id = :invoice_id"
        ),
        {"invoice_id": context["invoice_id"]},
    ).scalar_one()

    assert invoice_status == "rejected"



def test_reviewer_with_wrong_role_cannot_approve(
    client,
    db_connection,
):
    context = create_approval_decision_context(
        client,
        db_connection,
        suffix="103",
        reviewer_role="department_manager",
    )

    response = client.post(
        f"/api/v1/approvals/{context['approval_id']}/approve",
        json={
            "reviewer_id": context["reviewer_id"],
        },
    )

    assert response.status_code == 403

    assert response.json()["detail"] == (
        "Reviewer does not have the required role."
    )



def test_inactive_reviewer_cannot_approve(
    client,
    db_connection,
):
    context = create_approval_decision_context(
        client,
        db_connection,
        suffix="104",
        reviewer_active=False,
    )

    response = client.post(
        f"/api/v1/approvals/{context['approval_id']}/approve",
        json={
            "reviewer_id": context["reviewer_id"],
        },
    )

    assert response.status_code == 403

    assert response.json()["detail"] == (
        "Reviewer account is inactive."
    )




def test_nonexistent_reviewer_cannot_approve(
    client,
    db_connection,
):
    context = create_approval_decision_context(
        client,
        db_connection,
        suffix="105",
    )

    response = client.post(
        f"/api/v1/approvals/{context['approval_id']}/approve",
        json={
            "reviewer_id": 999999999,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Reviewer not found."



def test_completed_approval_cannot_be_decided_again(
    client,
    db_connection,
):
    context = create_approval_decision_context(
        client,
        db_connection,
        suffix="106",
    )

    first_response = client.post(
        f"/api/v1/approvals/{context['approval_id']}/approve",
        json={
            "reviewer_id": context["reviewer_id"],
        },
    )

    assert first_response.status_code == 200

    second_response = client.post(
        f"/api/v1/approvals/{context['approval_id']}/reject",
        json={
            "reviewer_id": context["reviewer_id"],
        },
    )

    assert second_response.status_code == 409

    assert second_response.json()["detail"] == (
        "Invoice approval is not pending."
    )




def test_decide_nonexistent_approval(client):
    response = client.post(
        "/api/v1/approvals/999999/approve",
        json={
            "reviewer_id": 1,
        },
    )

    assert response.status_code == 404


