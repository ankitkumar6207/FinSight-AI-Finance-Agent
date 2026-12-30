import pytest
import redis
import requests

from app.db.models import GmailAccount
from app.db.session import SessionLocal

RESULT = {"read": 2, "saved": 1, "joined": 0, "needs_review": 0, "remaining": 0}


# Helper functions

def login_with_gmail(client, email):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    user_id = client.post("/auth/register", json=data).json()["id"]
    response = client.post("/auth/login", data={"username": email, "password": "mypassword1"})

    with SessionLocal() as db:
        db.add(GmailAccount(user_id=user_id, gmail_address=email, encrypted_token="x", months=1))
        db.commit()
    return user_id, {"Authorization": f"Bearer {response.json()['access_token']}"}


def set_google_error(monkeypatch, status_code):
    def fail(token):
        response = requests.Response()
        response.status_code = status_code
        raise requests.HTTPError(response=response)

    monkeypatch.setattr("app.gmail.sync.get_access_token", fail)


@pytest.fixture(autouse=True)
def fake_gmail(monkeypatch):
    monkeypatch.setattr("app.gmail.sync.decrypt", lambda token: "refresh-1")
    monkeypatch.setattr("app.gmail.sync.get_access_token", lambda token: "access-1")
    monkeypatch.setattr("app.gmail.sync.sync_emails", lambda db, account, token: RESULT)


# Only one sync at a time

def test_second_sync_must_wait(client, fake_redis):
    user_id, asha = login_with_gmail(client, "asha@example.com")
    fake_redis.notes[f"sync:{user_id}"] = "running"

    assert client.post("/gmail/sync", headers=asha).status_code == 409


def test_one_user_does_not_block_another(client, fake_redis):
    asha_id, _ = login_with_gmail(client, "asha@example.com")
    _, ravi = login_with_gmail(client, "ravi@example.com")
    fake_redis.notes[f"sync:{asha_id}"] = "running"
    assert client.post("/gmail/sync", headers=ravi).status_code == 200


def test_lock_is_removed_after_an_error(client, monkeypatch, fake_redis):
    _, asha = login_with_gmail(client, "asha@example.com")
    set_google_error(monkeypatch, 503)
    client.post("/gmail/sync", headers=asha)
    assert fake_redis.notes == {}


def test_sync_now_works_without_redis(client, monkeypatch, fake_redis):
    def fail(*args, **kwargs):
        raise redis.ConnectionError()

    monkeypatch.setattr(fake_redis, "set", fail)
    monkeypatch.setattr(fake_redis, "delete", fail)
    _, asha = login_with_gmail(client, "asha@example.com")
    assert client.post("/gmail/sync", headers=asha).status_code == 200


# When Google ends our access

def test_ended_access_asks_to_connect_again(client, monkeypatch):
    _, asha = login_with_gmail(client, "asha@example.com")
    set_google_error(monkeypatch, 400)

    response = client.post("/gmail/sync", headers=asha)
    assert response.status_code == 400
    assert "connect Gmail again" in response.json()["detail"]
    assert client.get("/gmail", headers=asha).json()["needs_reconnect"] is True


def test_temporary_google_error_does_not_ask_to_connect_again(client, monkeypatch):
    _, asha = login_with_gmail(client, "asha@example.com")
    set_google_error(monkeypatch, 503)

    assert client.post("/gmail/sync", headers=asha).status_code == 400
    assert client.get("/gmail", headers=asha).json()["needs_reconnect"] is False