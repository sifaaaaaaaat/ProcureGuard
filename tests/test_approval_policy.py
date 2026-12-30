def create_test_policy(
    client,
    name="POLICY-TEST-001",
    threshold="1000.00",
    currency="USD",
    required_role="department_manager",
    is_active=True,
):
    response = client.post(
        "/api/v1/approval-policies/",
        json={
            "name": name,
            "description": "Test approval policy",
            "threshold_amount": threshold,
            "currency_code": currency,
            "required_role": required_role,
            "is_active": is_active,
        },
    )

    return response



def test_create_approval_policy(client):
    response = create_test_policy(client)

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "POLICY-TEST-001"
    assert data["threshold_amount"] == "1000.00"
    assert data["currency_code"] == "USD"
    assert data["required_role"] == "department_manager"
    assert data["is_active"] is True




def test_list_approval_policies(client):
    create_test_policy(client, name="POLICY-LIST-001")
    create_test_policy(
        client,
        name="POLICY-LIST-002",
        threshold="2000.00",
    )

    response = client.get("/api/v1/approval-policies/")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2

    names = {policy["name"] for policy in data}

    assert "POLICY-LIST-001" in names
    assert "POLICY-LIST-002" in names



def test_list_active_approval_policies(client):
    create_test_policy(
        client,
        name="POLICY-ACTIVE",
        is_active=True,
    )

    create_test_policy(
        client,
        name="POLICY-INACTIVE",
        threshold="2000.00",
        is_active=False,
    )

    response = client.get(
        "/api/v1/approval-policies/?active_only=true"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["name"] == "POLICY-ACTIVE"



def test_get_approval_policy_by_id(client):
    created = create_test_policy(client).json()

    response = client.get(
        f"/api/v1/approval-policies/{created['id']}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]
    assert response.json()["name"] == "POLICY-TEST-001"




def test_update_approval_policy(client):
    created = create_test_policy(client).json()

    response = client.patch(
        f"/api/v1/approval-policies/{created['id']}",
        json={
            "name": "POLICY-UPDATED",
            "threshold_amount": "1500.00",
            "required_role": "finance_manager",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == "POLICY-UPDATED"
    assert data["threshold_amount"] == "1500.00"
    assert data["required_role"] == "finance_manager"




def test_deactivate_approval_policy(client):
    created = create_test_policy(client).json()

    response = client.patch(
        f"/api/v1/approval-policies/{created['id']}",
        json={
            "is_active": False,
        },
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False




def test_duplicate_approval_policy_name(client):
    first = create_test_policy(
        client,
        name="POLICY-DUPLICATE",
    )

    second = create_test_policy(
        client,
        name="POLICY-DUPLICATE",
        threshold="2000.00",
    )

    assert first.status_code == 201
    assert second.status_code == 409



def test_duplicate_currency_threshold(client):
    first = create_test_policy(
        client,
        name="POLICY-THRESHOLD-001",
        threshold="5000.00",
        currency="USD",
    )

    second = create_test_policy(
        client,
        name="POLICY-THRESHOLD-002",
        threshold="5000.00",
        currency="USD",
    )

    assert first.status_code == 201
    assert second.status_code == 409




def test_invalid_approval_role(client):
    response = client.post(
        "/api/v1/approval-policies/",
        json={
            "name": "POLICY-INVALID-ROLE",
            "threshold_amount": "1000.00",
            "currency_code": "USD",
            "required_role": "admin",
            "is_active": True,
        },
    )

    assert response.status_code == 422




def test_get_nonexistent_approval_policy(client):
    response = client.get(
        "/api/v1/approval-policies/999999"
    )

    assert response.status_code == 404




def test_update_nonexistent_approval_policy(client):
    response = client.patch(
        "/api/v1/approval-policies/999999",
        json={
            "is_active": False,
        },
    )

    assert response.status_code == 404