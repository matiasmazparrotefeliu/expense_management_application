import jwt
import pytest
from datetime import datetime, timedelta

from src.auth.security import ALGORITHM, DEFAULT_SECRET_KEY, SECRET_KEY, resolve_secret_key

USER_PAYLOAD = {
    "name": "matute92",
    "email": "matumazparrote@gmail.com",
    "password": "francia",
}


@pytest.fixture
def registered_user(client):
    response = client.post("/users/new", json=USER_PAYLOAD)
    assert response.status_code == 201
    return response.json()


def test_register_creates_user(client):
    response = client.post("/users/new", json=USER_PAYLOAD)

    assert response.status_code == 201
    user = response.json()
    assert user["name"] == USER_PAYLOAD["name"]
    assert user["email"] == USER_PAYLOAD["email"]
    assert user["accounts"] == []
    assert user["id"] > 0
    assert "password" not in user


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"email": "a@b.com", "password": "secret"}, id="missing-name"),
        pytest.param({"name": "noemail", "password": "secret"}, id="missing-email"),
        pytest.param({"name": "nopass", "email": "a@b.com"}, id="missing-password"),
    ],
)
def test_register_missing_fields_returns_422(client, payload):
    response = client.post("/users/new", json=payload)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"name": "", "email": "a@b.com", "password": "secret"}, id="empty-name"),
        pytest.param({"name": "noemail", "email": "", "password": "secret"}, id="empty-email"),
        pytest.param({"name": "nopass", "email": "a@b.com", "password": ""}, id="empty-password"),
    ],
)
def test_register_empty_fields_returns_400(client, payload):
    response = client.post("/users/new", json=payload)

    assert response.status_code == 400


def test_register_duplicate_user_returns_409(client):
    first = client.post("/users/new", json=USER_PAYLOAD)
    assert first.status_code == 201

    second = client.post("/users/new", json=USER_PAYLOAD)
    assert second.status_code == 409
    assert second.json()["detail"] == "A user with that name or email already exists"

    duplicate_email = client.post(
        "/users/new",
        json={"name": "otro_nombre", "email": USER_PAYLOAD["email"], "password": "secret"},
    )
    assert duplicate_email.status_code == 409


def test_login_success_returns_token(client, registered_user):
    response = client.post(
        "/users/login",
        json={"email": USER_PAYLOAD["email"], "password": USER_PAYLOAD["password"]},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]

    user = data["user"]
    assert user["id"] == registered_user["id"]
    assert user["name"] == USER_PAYLOAD["name"]
    assert user["email"] == USER_PAYLOAD["email"]
    assert user["accounts"] == []
    assert "password" not in user

    claims = jwt.decode(data["access_token"], SECRET_KEY, algorithms=[ALGORITHM], leeway=1)
    assert set(claims.keys()) == {"sub", "exp", "iat"}
    assert claims["sub"] == str(registered_user["id"])
    assert "password" not in claims


def test_login_wrong_password_returns_400(client, registered_user):
    response = client.post(
        "/users/login",
        json={"email": USER_PAYLOAD["email"], "password": "wrong-password"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid credentials"


def test_login_user_not_found_returns_404(client):
    response = client.post(
        "/users/login",
        json={"email": "unknown@example.com", "password": "whatever"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


@pytest.mark.parametrize(
    "app_env,key,expectation",
    [
        pytest.param("prod", None, "raises", id="prod-missing"),
        pytest.param("prod", "", "raises", id="prod-empty"),
        pytest.param(
            "prod",
            DEFAULT_SECRET_KEY,
            "raises",
            id="prod-default",
        ),
        pytest.param("prod", "too-short", "raises", id="prod-too-short"),
        pytest.param("prod", " " * 40, "raises", id="prod-whitespace"),
        pytest.param(
            "prod",
            "a-strong-secret-key-with-more-than-32-chars",
            "ok",
            id="prod-valid",
        ),
        pytest.param("dev", None, "default", id="dev-missing-fallback"),
        pytest.param(
            "dev",
            "custom-key-12345678901234567890",
            "custom",
            id="dev-custom-kept",
        ),
    ],
)
def test_resolve_secret_key_fail_fast_in_prod(app_env, key, expectation):
    """F-01: en prod una clave ausente, vacía, por defecto o corta lanza
    RuntimeError al importar seguridad; en dev se aplica el fallback."""
    if expectation == "raises":
        with pytest.raises(RuntimeError):
            resolve_secret_key(app_env, key)
    elif expectation == "default":
        assert resolve_secret_key(app_env, key) == DEFAULT_SECRET_KEY
    else:
        assert resolve_secret_key(app_env, key) == key


def _expired_token() -> str:
    """Firma un token vencido con la SECRET_KEY del entorno de prueba."""
    return jwt.encode(
        {
            "sub": "1",
            "exp": datetime.utcnow() - timedelta(minutes=5),
            "iat": datetime.utcnow() - timedelta(minutes=10),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


@pytest.mark.parametrize(
    "method,path,payload,expected",
    [
        pytest.param("GET", "/health", None, 200, id="health"),
        pytest.param(
            "POST", "/users/login",
            {"email": USER_PAYLOAD["email"], "password": USER_PAYLOAD["password"]},
            200, id="login",
        ),
        pytest.param(
            "POST", "/users/new",
            {"name": "public_user", "email": "public@example.com", "password": "secret"},
            201, id="register",
        ),
    ],
)
def test_expired_token_does_not_block_public_routes(client, registered_user, method, path, payload, expected):
    """F-02: las rutas públicas no fallan con 401 por un header vencido."""
    headers = {"Authorization": f"Bearer {_expired_token()}"}
    response = client.request(method, path, json=payload, headers=headers)
    assert response.status_code == expected, response.text


def test_non_numeric_sub_returns_401_not_500(client, registered_user):
    """F-04: un claim sub no numérico devuelve 401 Invalid token, nunca 500."""
    token = jwt.encode({"sub": "abc"}, SECRET_KEY, algorithm=ALGORITHM)
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/accounts/", headers=headers)
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token"