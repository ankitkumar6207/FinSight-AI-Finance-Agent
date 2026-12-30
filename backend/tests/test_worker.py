import pytest

from app.db.models import GmailAccount
from app.db.session import SessionLocal
from app.worker import sync_all_users, sync_user

RESULT = {"read": 2, "saved": 1, "joined": 0, "needs_review": 0, "remaining": 0}


# Helper functions

def login_with_gmail(client, email, needs_reconnect=False):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    user_id = client.post("/auth/register", json=data).json()["id"]

    with SessionLocal() as db:
        db.add(GmailAccount(
            user_id=user_id,
            gmail_address=email,
            encrypted_token="x",
            months=1,
            needs_reconnect=needs_reconnect,
        ))
        db.commit()
    return user_id


@pytest.fixture(autouse=True)
def fake_gmail(monkeypatch):
    monkeypatch.setattr("app.gmail.sync.decrypt", lambda token: "refresh-1")
    monkeypatch.setattr("app.gmail.sync.get_access_token", lambda token: "access-1")
    monkeypatch.setattr("app.gmail.sync.sync_emails", lambda db, account, token: RESULT)


# The worker

def test_worker_syncs_a_user(client):
    user_id = login_with_gmail(client, "asha@example.com")
    assert sync_user(user_id) == "2 emails read, 1 payments saved"


def test_every_connected_user_gets_a_job(client, monkeypatch):
    asha_id = login_with_gmail(client, "asha@example.com")
    ravi_id = login_with_gmail(client, "ravi@example.com")
    login_with_gmail(client, "meera@example.com", needs_reconnect=True)

    jobs = []
    monkeypatch.setattr("app.worker.sync_user.delay", jobs.append)
    sync_all_users()
    assert sorted(jobs) == [asha_id, ravi_id]


def test_user_without_gmail_is_skipped(client):
    assert sync_user(999) == "Gmail is not connected"