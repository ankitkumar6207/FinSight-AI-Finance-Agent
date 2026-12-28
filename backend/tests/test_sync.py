import base64
from datetime import date
from decimal import Decimal

import pytest
import requests

from app.db.models import Email, GmailAccount, Transaction
from app.db.session import SessionLocal
from app.gmail.messages import get_text, read_message
from app.transactions.category import find_known_category

PAYMENT = {
    "type": "transaction",
    "amount": Decimal("499.00"),
    "date": date(2027, 1, 6),
    "merchant": "Swiggy",
    "read_by": "spaCy",
    "needs_review": False,
}


# Helper functions

def encode(text):
    return base64.urlsafe_b64encode(text.encode()).decode()


def create_message(gmail_id, text="Rs.499 paid"):
    return {
        "id": gmail_id,
        "internalDate": "1799206272000",
        "payload": {
            "mimeType": "text/plain",
            "headers": [
                {"name": "From", "value": "My Bank <Alerts@Bank.example>"},
                {"name": "Subject", "value": "Debit alert"},
            ],
            "body": {"data": encode(text)},
        },
    }


def login_with_gmail(client, email):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    user_id = client.post("/auth/register", json=data).json()["id"]
    response = client.post("/auth/login", data={"username": email, "password": "mypassword1"})

    with SessionLocal() as db:
        db.add(GmailAccount(user_id=user_id, gmail_address=email, encrypted_token="x", months=1))
        db.commit()
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def count(table):
    with SessionLocal() as db:
        return db.query(table).count()


@pytest.fixture(autouse=True)
def fake_gmail(monkeypatch):
    # No test talks to the real Gmail
    monkeypatch.setattr("app.gmail.router.decrypt", lambda token: "refresh-1")
    monkeypatch.setattr("app.gmail.router.get_access_token", lambda token: "access-1")
    monkeypatch.setattr("app.gmail.sync.find_message_ids", lambda token, query: ["a", "b"])
    monkeypatch.setattr("app.gmail.sync.get_message", lambda token, gmail_id: create_message(gmail_id))
    monkeypatch.setattr("app.gmail.sync.read_email", lambda subject, text, **details: dict(PAYMENT))


# Reading the text of an email

def test_html_email_becomes_lines_of_text():
    html = "<style>p {color: red}</style><p>Rs.499 &amp; more<br>debited</p><script>x()</script>"
    payload = {
        "mimeType": "multipart/mixed",
        "parts": [
            {
                "mimeType": "multipart/alternative",
                "parts": [
                    {"mimeType": "text/plain", "body": {"data": encode("Open in browser")}},
                    {"mimeType": "text/html", "body": {"data": encode(html)}},
                ],
            }
        ],
    }
    assert get_text(payload) == "Rs.499 & more\ndebited"


def test_sender_is_only_the_email_address():
    assert read_message(create_message("a"))["sender"] == "alerts@bank.example"


# Syncing

def test_sync_saves_payments(client):
    asha = login_with_gmail(client, "asha@example.com")
    response = client.post("/gmail/sync", headers=asha)

    assert response.json() == {"read": 2, "saved": 2, "joined": 0, "needs_review": 0, "remaining": 0}
    assert client.get("/transactions", headers=asha).json()[0]["category"] == "Food"
    assert client.get("/gmail", headers=asha).json()["last_synced_at"] is not None


def test_same_email_is_read_only_once(client):
    asha = login_with_gmail(client, "asha@example.com")
    client.post("/gmail/sync", headers=asha)
    assert client.post("/gmail/sync", headers=asha).json()["read"] == 0
    assert count(Transaction) == 2


def test_sync_works_when_only_the_payments_are_left(client):
    asha = login_with_gmail(client, "asha@example.com")
    client.post("/gmail/sync", headers=asha)

    # The emails are deleted, but their payments are still there
    with SessionLocal() as db:
        db.query(Email).delete()
        db.commit()

    assert client.post("/gmail/sync", headers=asha).status_code == 200
    assert count(Email) == 2
    assert count(Transaction) == 2


def test_promotion_is_remembered_but_not_saved_as_payment(client, monkeypatch):
    monkeypatch.setattr(
        "app.gmail.sync.read_email", lambda subject, text, **details: {"type": "promotion"}
    )
    asha = login_with_gmail(client, "asha@example.com")
    client.post("/gmail/sync", headers=asha)
    assert count(Email) == 2
    assert count(Transaction) == 0


def test_real_emails_are_never_sent_to_gemini(client, monkeypatch):
    def read(subject, text, **details):
        assert details["use_gemini"] is False
        return {**PAYMENT, "merchant": "Rahul Sharma"}

    def fail(merchant):
        raise AssertionError("Gemini was called")

    monkeypatch.setattr("app.gmail.sync.read_email", read)
    monkeypatch.setattr("app.transactions.category.ask_gemini", fail)
    asha = login_with_gmail(client, "asha@example.com")
    client.post("/gmail/sync", headers=asha)
    assert client.get("/transactions", headers=asha).json()[0]["category"] == "Other"


def test_sender_and_day_are_given_to_the_reader(client, monkeypatch):
    seen = {}

    def read(subject, text, **details):
        seen.update(details)
        return {"type": "other"}

    monkeypatch.setattr("app.gmail.sync.read_email", read)
    asha = login_with_gmail(client, "asha@example.com")
    client.post("/gmail/sync", headers=asha)
    assert seen["sender"] == "alerts@bank.example"
    assert seen["sender_name"] == "My Bank"
    assert seen["received_on"] == date(2027, 1, 6)


def test_card_bill_is_saved_with_its_own_type(client, monkeypatch):
    result = {**PAYMENT, "type": "card_bill", "merchant": "Credit card bill"}
    monkeypatch.setattr("app.gmail.sync.read_email", lambda subject, text, **details: dict(result))
    asha = login_with_gmail(client, "asha@example.com")
    client.post("/gmail/sync", headers=asha)

    transaction = client.get("/transactions", headers=asha).json()[0]
    assert transaction["type"] == "card_bill"
    assert transaction["category"] == "Bills"


def test_long_inbox_is_read_in_parts(client, monkeypatch):
    monkeypatch.setattr("app.gmail.sync.MAX_EMAILS", 1)
    asha = login_with_gmail(client, "asha@example.com")
    assert client.post("/gmail/sync", headers=asha).json()["remaining"] == 1
    assert client.post("/gmail/sync", headers=asha).json()["remaining"] == 0


def test_emails_read_before_an_error_are_kept(client, monkeypatch):
    def get_message(token, gmail_id):
        if gmail_id == "b":
            raise requests.ConnectionError()
        return create_message(gmail_id)

    monkeypatch.setattr("app.gmail.sync.get_message", get_message)
    asha = login_with_gmail(client, "asha@example.com")
    assert client.post("/gmail/sync", headers=asha).status_code == 400
    assert count(Transaction) == 1


def test_expired_connection_asks_to_connect_again(client, monkeypatch):
    def fail(token):
        raise requests.HTTPError()

    monkeypatch.setattr("app.gmail.router.get_access_token", fail)
    asha = login_with_gmail(client, "asha@example.com")
    response = client.post("/gmail/sync", headers=asha)
    assert response.status_code == 400
    assert "connect Gmail again" in response.json()["detail"]


def test_each_user_gets_only_their_own_payments(client):
    asha = login_with_gmail(client, "asha@example.com")
    ravi = login_with_gmail(client, "ravi@example.com")
    client.post("/gmail/sync", headers=asha)
    assert len(client.get("/transactions", headers=asha).json()) == 2
    assert client.get("/transactions", headers=ravi).json() == []


# Well-known shops

def test_known_shops_need_a_whole_word():
    assert find_known_category("SWIGGY INSTAMART") == "Food"
    assert find_known_category("Amazon Prime") == "Subscription"
    assert find_known_category("Coca Cola Shop") is None