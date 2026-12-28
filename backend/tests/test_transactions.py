from datetime import date
from decimal import Decimal

import pytest

EMAIL_TEXT = "Rs.499 was debited from your account at StreamApp on 15 Dec 2026."

RESULT = {
    "type": "transaction",
    "amount": Decimal("499.00"),
    "date": date(2026, 12, 15),
    "merchant": "StreamApp",
    "read_by": "spaCy",
    "needs_review": False,
}


# Helper functions

def set_email_result(monkeypatch, result):
    # The trained models are not on GitHub, so we use a fake reader
    monkeypatch.setattr("app.transactions.router.read_email", lambda subject, text: result)


def login_as(client, email):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    client.post("/auth/register", json=data)
    response = client.post("/auth/login", data={"username": email, "password": "mypassword1"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def add_email(client, user, text=EMAIL_TEXT):
    return client.post("/transactions/from-email", json={"text": text}, headers=user)


@pytest.fixture(autouse=True)
def fake_ai(monkeypatch):
    # Runs before every test, so no test calls the real Gemini
    set_email_result(monkeypatch, RESULT)
    monkeypatch.setattr("app.transactions.category.ask_gemini", lambda merchant: "Subscription")


# Adding emails

def test_email_is_saved_as_transaction(client):
    asha = login_as(client, "asha@example.com")
    response = add_email(client, asha)

    assert response.status_code == 200
    assert response.json()["saved"] is True
    transaction = response.json()["transaction"]
    assert transaction["amount"] == "499.00"
    assert transaction["merchant"] == "StreamApp"
    assert transaction["category"] == "Subscription"


def test_promotion_is_not_saved(client, monkeypatch):
    asha = login_as(client, "asha@example.com")
    set_email_result(monkeypatch, {"type": "promotion"})

    response = add_email(client, asha)
    assert response.json()["saved"] is False
    assert client.get("/transactions", headers=asha).json() == []


def test_same_email_is_not_saved_twice(client):
    asha = login_as(client, "asha@example.com")
    add_email(client, asha)
    assert add_email(client, asha).status_code == 409
    assert len(client.get("/transactions", headers=asha).json()) == 1


def test_two_users_can_save_the_same_email(client):
    asha = login_as(client, "asha@example.com")
    ravi = login_as(client, "ravi@example.com")
    assert add_email(client, asha).status_code == 200
    assert add_email(client, ravi).status_code == 200


def test_category_is_other_when_gemini_fails(client, monkeypatch):
    def fail(merchant):
        raise RuntimeError("Gemini is down")

    monkeypatch.setattr("app.transactions.category.ask_gemini", fail)
    asha = login_as(client, "asha@example.com")
    response = add_email(client, asha)
    assert response.json()["transaction"]["category"] == "Other"


# Keeping users apart

def test_login_is_required(client):
    assert client.get("/transactions").status_code == 401
    assert client.post("/transactions/from-email", json={"text": "hi"}).status_code == 401


def test_user_sees_only_their_own_transactions(client):
    asha = login_as(client, "asha@example.com")
    ravi = login_as(client, "ravi@example.com")
    add_email(client, asha)

    assert len(client.get("/transactions", headers=asha).json()) == 1
    assert client.get("/transactions", headers=ravi).json() == []


def test_user_cannot_change_someone_elses_transaction(client):
    asha = login_as(client, "asha@example.com")
    ravi = login_as(client, "ravi@example.com")
    transaction_id = add_email(client, asha).json()["transaction"]["id"]

    response = client.patch(
        f"/transactions/{transaction_id}", json={"amount": "1"}, headers=ravi
    )
    assert response.status_code == 404
    assert client.get("/transactions", headers=asha).json()[0]["amount"] == "499.00"


# Correcting transactions

def test_filling_missing_amount_finishes_the_review(client, monkeypatch):
    asha = login_as(client, "asha@example.com")
    set_email_result(monkeypatch, {**RESULT, "amount": None, "needs_review": True})
    transaction_id = add_email(client, asha).json()["transaction"]["id"]

    response = client.patch(
        f"/transactions/{transaction_id}", json={"amount": "499"}, headers=asha
    )
    assert response.json()["amount"] == "499.00"
    assert response.json()["needs_review"] is False


def test_user_category_is_remembered_for_next_time(client):
    asha = login_as(client, "asha@example.com")
    ravi = login_as(client, "ravi@example.com")
    transaction_id = add_email(client, asha).json()["transaction"]["id"]
    client.patch(f"/transactions/{transaction_id}", json={"category": "Shopping"}, headers=asha)

    new_email = "Rs.499 was debited from your account at StreamApp on 15 Jan 2027."
    assert add_email(client, asha, new_email).json()["transaction"]["category"] == "Shopping"
    assert add_email(client, ravi, new_email).json()["transaction"]["category"] == "Subscription"


# Deleting transactions

def test_user_can_delete_a_transaction(client):
    asha = login_as(client, "asha@example.com")
    transaction_id = add_email(client, asha).json()["transaction"]["id"]

    assert client.delete(f"/transactions/{transaction_id}", headers=asha).status_code == 204
    assert client.get("/transactions", headers=asha).json() == []


def test_user_cannot_delete_someone_elses_transaction(client):
    asha = login_as(client, "asha@example.com")
    ravi = login_as(client, "ravi@example.com")
    transaction_id = add_email(client, asha).json()["transaction"]["id"]

    assert client.delete(f"/transactions/{transaction_id}", headers=ravi).status_code == 404
    assert len(client.get("/transactions", headers=asha).json()) == 1