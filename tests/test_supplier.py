def test_create_supplier_success(client):
    payload = {
        "supplier_code": "TEST-001",
        "name": "Test Supplier",
        "email": "test@example.com",
    }

    response = client.post(
        "/api/v1/suppliers/",
        json=payload,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["supplier_code"] == "TEST-001"
    assert data["name"] == "Test Supplier"
    assert data["is_active"] is True


def test_duplicate_supplier_code(client):
    payload = {
        "supplier_code": "TEST-002",
        "name": "Test Supplier",
    }

    first_response = client.post(
        "/api/v1/suppliers/",
        json=payload,
    )

    second_response = client.post(
        "/api/v1/suppliers/",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_invalid_supplier_email(client):
    payload = {
        "supplier_code": "TEST-003",
        "name": "Test Supplier",
        "email": "not-an-email",
    }

    response = client.post(
        "/api/v1/suppliers/",
        json=payload,
    )

    assert response.status_code == 422