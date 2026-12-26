from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings
from app.db.models import User
from app.db.session import SessionLocal

EMAIL = "asha@example.com"
PASSWORD = "mypassword1"


# Helper functions

def register(client, email=EMAIL, password=PASSWORD):
    data = {"full_name": "Asha", "email": email, "password": password}
    return client.post("/auth/register", json=data)


def login(client, email=EMAIL, password=PASSWORD):
    return client.post("/auth/login", data={"username": email, "password": password})


def get_profile(client, token):
    return client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})


def google_login(client, monkeypatch, google_info):
    # Replace the real Google check with a fake reply
    monkeypatch.setattr("app.auth.router.verify_google_token", lambda token: google_info)
    return client.post("/auth/google", json={"credential": "fake"})


def get_users():
    with SessionLocal() as db:
        return db.query(User).all()


# Health

def test_health_shows_api_and_database_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"api": "ok", "database": "ok"}


# Register

def test_register_does_not_return_password(client):
    response = register(client)
    assert response.status_code == 201
    assert response.json()["email"] == EMAIL
    assert "password" not in response.text


def test_password_is_stored_as_hash(client):
    register(client)
    user = get_users()[0]
    assert user.hashed_password != PASSWORD
    assert user.hashed_password.startswith("$argon2")


def test_duplicate_email_is_rejected(client):
    register(client)
    response = register(client, email=EMAIL.upper())
    assert response.status_code == 409


def test_invalid_email_is_rejected(client):
    response = register(client, email="not-an-email")
    assert response.status_code == 422


def test_short_password_is_rejected(client):
    response = register(client, password="1234567")
    assert response.status_code == 422


# Login

def test_login_returns_token(client):
    register(client)
    response = login(client)
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_wrong_password_and_unknown_email_show_same_error(client):
    register(client)
    wrong_password = login(client, password="wrongpassword")
    unknown_email = login(client, email="nobody@example.com")

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


# Profile

def test_profile_opens_with_valid_token(client):
    register(client)
    token = login(client).json()["access_token"]
    response = get_profile(client, token)
    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


def test_profile_is_blocked_without_token(client):
    assert client.get("/auth/me").status_code == 401


def test_fake_token_is_rejected(client):
    user_id = register(client).json()["id"]
    expire = datetime.now(timezone.utc) + timedelta(hours=1)
    wrong_key = "x" * 64
    token = jwt.encode({"sub": str(user_id), "exp": expire}, wrong_key, algorithm="HS256")
    assert get_profile(client, token).status_code == 401


def test_expired_token_is_rejected(client):
    user_id = register(client).json()["id"]
    expired = datetime.now(timezone.utc) - timedelta(minutes=1)
    data = {"sub": str(user_id), "exp": expired}
    token = jwt.encode(data, settings.jwt_secret_key, algorithm="HS256")
    assert get_profile(client, token).status_code == 401


def test_each_user_sees_only_their_own_profile(client):
    register(client, email="asha@example.com")
    register(client, email="ravi@example.com")

    asha_token = login(client, email="asha@example.com").json()["access_token"]
    ravi_token = login(client, email="ravi@example.com").json()["access_token"]

    assert get_profile(client, asha_token).json()["email"] == "asha@example.com"
    assert get_profile(client, ravi_token).json()["email"] == "ravi@example.com"


# Google login

GOOGLE_INFO = {"sub": "google-123", "email": "gita@gmail.com", "name": "Gita"}


def test_google_login_creates_new_user(client, monkeypatch):
    response = google_login(client, monkeypatch, GOOGLE_INFO)
    token = response.json()["access_token"]
    assert get_profile(client, token).json()["email"] == "gita@gmail.com"

    user = get_users()[0]
    assert user.google_id == "google-123"
    assert user.hashed_password is None


def test_second_google_login_does_not_create_duplicate(client, monkeypatch):
    google_login(client, monkeypatch, GOOGLE_INFO)
    response = google_login(client, monkeypatch, GOOGLE_INFO)
    assert response.status_code == 200
    assert len(get_users()) == 1


def test_google_login_is_blocked_for_password_account(client, monkeypatch):
    register(client, email="gita@gmail.com")
    response = google_login(client, monkeypatch, GOOGLE_INFO)
    assert response.status_code == 409


def test_invalid_google_token_is_rejected(client, monkeypatch):
    response = google_login(client, monkeypatch, None)
    assert response.status_code == 401
    assert len(get_users()) == 0