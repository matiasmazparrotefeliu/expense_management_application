import pytest


def test_create_account_valid_payload_returns_201(client, auth_headers, account_payload):
    headers = auth_headers()
    response = client.post(
        "/accounts/new",
        json=account_payload(balance=1250.5, bank="Banco Nación"),
        headers=headers,
    )

    assert response.status_code == 201
    account = response.json()
    assert account["name"] == "Home"
    assert account["currency"] == "USD"
    assert account["balance"] == 1250.5
    assert account["bank"] == "Banco Nación"
    assert account["accumulated_base_balance"] == 0
    assert account["is_active"] is True
    assert account["id"] > 0


def test_create_account_with_base_balance_and_update_it(client, auth_headers, account_payload):
    """The accumulated base balance is set at creation and editable afterwards
    through `PUT /accounts/{id}` (`AccountUpdate`)."""
    headers = auth_headers()
    created = client.post(
        "/accounts/new",
        json=account_payload(accumulated_base_balance=3565459.95),
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json()["accumulated_base_balance"] == 3565459.95

    updated = client.put("/accounts/1", json={"accumulated_base_balance": 3600000}, headers=headers)

    assert updated.status_code == 200
    assert updated.json()["accumulated_base_balance"] == 3600000.0
    assert updated.json()["balance"] == 400.0


@pytest.mark.parametrize(
    "payload,use_update",
    [
        pytest.param({"accumulated_base_balance": -1}, False, id="create-negative-base-balance"),
        pytest.param({"accumulated_base_balance": -0.01}, False, id="create-fractional-negative"),
        pytest.param({"accumulated_base_balance": -0.01}, True, id="update-negative-base-balance"),
    ],
)
def test_accumulated_base_balance_rejects_negative(client, auth_headers, account_payload, payload, use_update):
    headers = auth_headers()
    if use_update:
        client.post("/accounts/new", json=account_payload(), headers=headers)
        response = client.put("/accounts/1", json=payload, headers=headers)
    else:
        response = client.post("/accounts/new", json=account_payload(**payload), headers=headers)

    assert response.status_code == 422


def test_update_account_unknown_or_foreign_returns_404(client, auth_headers, account_payload):
    """Foreign ids cannot be found by the owner-scoped query, so both unknown
    and foreign targets share the 404 (mirrors the operation-delete scoping)."""
    headers = auth_headers()
    client.post("/accounts/new", json=account_payload(), headers=headers)
    other = auth_headers(name="another_user", email="another@example.com")
    foreign = client.post("/accounts/new", json=account_payload(), headers=other)
    assert foreign.status_code == 201

    foreign_update = client.put("/accounts/2", json={"accumulated_base_balance": 10}, headers=headers)
    unknown_update = client.put("/accounts/999", json={"accumulated_base_balance": 10}, headers=headers)

    assert foreign_update.status_code == 404
    assert unknown_update.status_code == 404


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"currency": "EUR"}, id="unsupported-currency"),
        pytest.param({"balance": 0}, id="zero-balance"),
        pytest.param({"balance": -1}, id="negative-balance"),
        pytest.param({"bank": None}, id="null-bank"),
        pytest.param({"bank": ""}, id="empty-bank"),
        pytest.param({"bank": "   "}, id="blank-bank"),
    ],
)
def test_create_account_rejects_invalid_payload(client, auth_headers, account_payload, overrides):
    headers = auth_headers()
    response = client.post("/accounts/new", json=account_payload(**overrides), headers=headers)

    assert response.status_code == 422


def test_create_account_requires_auth(client, account_payload):
    response = client.post("/accounts/new", json=account_payload())

    assert response.status_code == 401


def test_create_duplicate_account_name_returns_400(client, auth_headers, account_payload):
    headers = auth_headers()
    first = client.post("/accounts/new", json=account_payload(), headers=headers)
    assert first.status_code == 201

    second = client.post("/accounts/new", json=account_payload(currency="ARS"), headers=headers)

    assert second.status_code == 400
    assert "already exists" in second.json()["detail"]


def test_accounts_are_isolated_between_users(client, auth_headers, account_payload):
    user_one = auth_headers()
    user_two = auth_headers(name="another_user", email="another@example.com")

    client.post("/accounts/new", json=account_payload(), headers=user_one)

    user_two_accounts = client.get("/accounts/", headers=user_two).json()
    user_one_accounts = client.get("/accounts/", headers=user_one).json()

    assert user_two_accounts == []
    assert len(user_one_accounts) == 1


def test_get_accounts_returns_only_active(client, auth_headers, account_payload):
    headers = auth_headers()
    client.post("/accounts/new", json=account_payload(), headers=headers)

    accounts = client.get("/accounts/", headers=headers).json()

    assert len(accounts) == 1
    assert accounts[0]["name"] == "Home"
    assert accounts[0]["balance"] == 400.0
    assert accounts[0]["bank"] == "Test Bank"