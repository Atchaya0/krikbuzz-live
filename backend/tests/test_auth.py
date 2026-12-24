from datetime import datetime, timedelta, timezone
import jwt
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.auth import admin_user, current_user
from app.config import Settings
from app.main import create_app

SECRET = "test-key-only-not-for-production-123456"
FAN = {"email": "fan@example.com", "password": "StrongPassword123", "name": "Fan"}

@pytest.fixture
def client(tmp_path):
    settings = Settings("sqlite+aiosqlite:///" + (tmp_path / "test.db").as_posix(),
                        SECRET, ("http://localhost:5173",), "admin@example.com", "AdminPassword123456")
    app = create_app(settings, initialize_schema=True)

    @app.get("/test/account")
    async def account(user=Depends(current_user)):
        return {"id": user.id}

    @app.get("/test/admin")
    async def admin(user=Depends(admin_user)):
        return {"role": user.role}

    with TestClient(app) as test:
        yield test


def header(token):
    return {"Authorization": "Bearer " + token}


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_registration_login_and_roles(client):
    registration = client.post("/api/auth/signup", json=FAN)
    assert registration.status_code == 201
    assert registration.json()["user"]["role"] == "fan"
    assert "password_hash" not in registration.json()["user"]
    token = registration.json()["token"]
    assert client.get("/test/account", headers=header(token)).status_code == 200
    assert client.get("/test/admin", headers=header(token)).status_code == 403
    login = client.post("/api/auth/login", json={k: FAN[k] for k in ("email", "password")})
    assert login.status_code == 200
    assert login.json()["user"] == registration.json()["user"]
    admin = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "AdminPassword123456"})
    assert client.get("/test/admin", headers=header(admin.json()["token"])).status_code == 200


def test_duplicate_credentials_and_role_injection(client):
    assert client.post("/api/auth/signup", json={**FAN, "role": "admin"}).status_code == 422
    assert client.post("/api/auth/signup", json=FAN).status_code == 201
    assert client.post("/api/auth/signup", json=FAN).status_code == 409
    assert client.post("/api/auth/login", json={"email": FAN["email"], "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "unknown@example.com", "password": "wrong"}).status_code == 401


def test_missing_expired_tampered_token(client):
    assert client.get("/test/account").status_code == 401
    token = client.post("/api/auth/signup", json=FAN).json()["token"]
    parts = token.split(".")
    parts[2] = ("A" if parts[2][0] != "A" else "B") + parts[2][1:]
    assert client.get("/test/account", headers=header(".".join(parts))).status_code == 401
    expired = jwt.encode({"sub": "1", "iss": "krikbuzz-live",
                          "iat": datetime.now(timezone.utc)-timedelta(hours=2),
                          "exp": datetime.now(timezone.utc)-timedelta(hours=1)}, SECRET, algorithm="HS256")
    assert client.get("/test/account", headers=header(expired)).status_code == 401


def test_login_limit(client):
    for _ in range(10):
        assert client.post("/api/auth/login", json={"email": "unknown@example.com", "password": "bad"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "unknown@example.com", "password": "bad"}).status_code == 429


def test_registration_capacity(tmp_path, monkeypatch):
    from app import auth
    monkeypatch.setattr(auth, "MAX_USERS", 1)
    settings = Settings("sqlite+aiosqlite:///" + (tmp_path / "capacity.db").as_posix(),
                        "local-test-secret-longer-than-thirty-two-characters", ("http://localhost:5173",))
    with TestClient(create_app(settings, initialize_schema=True, start_workers=False)) as client:
        for index, expected in ((1, 201), (2, 503)):
            response = client.post("/api/auth/signup", json={"email":f"capacity{index}@example.com",
                "name":"Fan", "password":"SecurePassword12345"})
            assert response.status_code == expected
