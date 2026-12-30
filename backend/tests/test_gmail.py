import pytest
from cryptography.fernet import Fernet

from app.core.config import settings
from app.core.encryption import decrypt
from app.db.models import GmailAccount
from app.db.session import SessionLocal
from app.gmail.google import SCOPE, create_state, read_state

TOKENS = {"access_token": "access-1", "refresh_token": "refresh-1", "scope": SCOPE}


# Helper functions

def login_as(client, email):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    user_id = client.post("/auth/register", json=data).json()["id"]
    response = client.post("/auth/login", data={"username": email, "password": "mypassword1"})
    return user_id, {"Authorization": f"Bearer {response.json()['access_token']}"}


def connect(client, headers, state):
    return client.post("/gmail/connect", json={"code": "abc", "state": state}, headers=headers)


def get_saved_accounts():
    with SessionLocal() as db:
        return db.query(GmailAccount).all()


@pytest.fixture(autouse=True)
def fake_google(monkeypatch):
    # No test talks to the real Google
    monkeypatch.setattr(settings, "encryption_key", Fernet.generate_key().decode())
    monkeypatch.setattr("app.gmail.router.get_tokens", lambda code: TOKENS)
    monkeypatch.setattr("app.gmail.router.get_gmail_address", lambda token: "asha@gmail.com")
    monkeypatch.setattr("app.gmail.router.cancel_access", lambda token: None)


# Connecting

def test_gmail_is_not_connected_at_first(client):
    _, asha = login_as(client, "asha@example.com")
    assert client.get("/gmail", headers=asha).json()["connected"] is False


def test_default_is_one_month_and_read_only(client):
    _, asha = login_as(client, "asha@example.com")
    url = client.post("/gmail/connect-url", json={}, headers=asha).json()["url"]
    assert "gmail.readonly" in url

    state = url.split("state=")[1].split("&")[0]
    assert read_state(state)[1] == 1


def test_connect_saves_an_encrypted_token(client):
    user_id, asha = login_as(client, "asha@example.com")
    response = connect(client, asha, create_state(user_id, 3))

    assert response.status_code == 200
    assert response.json()["gmail_address"] == "asha@gmail.com"
    assert response.json()["months"] == 3
    assert "refresh-1" not in response.text

    account = get_saved_accounts()[0]
    assert account.encrypted_token != "refresh-1"
    assert decrypt(account.encrypted_token) == "refresh-1"


def test_link_started_by_someone_else_is_rejected(client):
    asha_id, _ = login_as(client, "asha@example.com")
    _, ravi = login_as(client, "ravi@example.com")
    response = connect(client, ravi, create_state(asha_id, 1))
    assert response.status_code == 400
    assert get_saved_accounts() == []


def test_fake_state_is_rejected(client):
    _, asha = login_as(client, "asha@example.com")
    assert connect(client, asha, "fake").status_code == 400


def test_state_cannot_be_used_to_log_in(client):
    user_id, _ = login_as(client, "asha@example.com")
    headers = {"Authorization": f"Bearer {create_state(user_id, 1)}"}
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_permission_not_given_is_rejected(client, monkeypatch):
    user_id, asha = login_as(client, "asha@example.com")
    tokens = {**TOKENS, "scope": "openid"}
    monkeypatch.setattr("app.gmail.router.get_tokens", lambda code: tokens)
    assert connect(client, asha, create_state(user_id, 1)).status_code == 400
    assert get_saved_accounts() == []


def test_connecting_again_does_not_create_a_second_account(client):
    user_id, asha = login_as(client, "asha@example.com")
    connect(client, asha, create_state(user_id, 1))
    connect(client, asha, create_state(user_id, 6))
    assert len(get_saved_accounts()) == 1
    assert get_saved_accounts()[0].months == 6

def test_connecting_again_turns_auto_sync_back_on(client):
    user_id, asha = login_as(client, "asha@example.com")
    connect(client, asha, create_state(user_id, 1))
    with SessionLocal() as db:
        db.query(GmailAccount).update({"needs_reconnect": True})
        db.commit()

    assert connect(client, asha, create_state(user_id, 1)).json()["needs_reconnect"] is False

# Settings and disconnecting

def test_months_can_be_changed(client):
    user_id, asha = login_as(client, "asha@example.com")
    connect(client, asha, create_state(user_id, 1))
    assert client.patch("/gmail", json={"months": 12}, headers=asha).json()["months"] == 12
    assert client.patch("/gmail", json={"months": 5}, headers=asha).status_code == 422


def test_disconnect_deletes_only_my_account(client):
    asha_id, asha = login_as(client, "asha@example.com")
    ravi_id, ravi = login_as(client, "ravi@example.com")
    connect(client, asha, create_state(asha_id, 1))
    connect(client, ravi, create_state(ravi_id, 1))

    assert client.delete("/gmail", headers=asha).status_code == 204
    assert client.get("/gmail", headers=asha).json()["connected"] is False
    assert client.get("/gmail", headers=ravi).json()["connected"] is True


def test_login_is_required(client):
    assert client.get("/gmail").status_code == 401
    assert client.delete("/gmail").status_code == 401