from datetime import date
from decimal import Decimal

import pytest

from app.dashboard.router import get_last_months
from app.db.models import Transaction
from app.db.session import SessionLocal


# Helper functions

def login_as(client, email):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    user_id = client.post("/auth/register", json=data).json()["id"]
    response = client.post("/auth/login", data={"username": email, "password": "mypassword1"})
    return user_id, {"Authorization": f"Bearer {response.json()['access_token']}"}


def add(user_id, amount, day="2026-10-08", **changes):
    values = {
        "type": "transaction",
        "merchant": "Loom Store",
        "category": "Shopping",
        "needs_review": False,
        **changes,
    }
    with SessionLocal() as db:
        db.add(Transaction(
            user_id=user_id,
            amount=Decimal(amount),
            transaction_date=date.fromisoformat(day),
            read_by="spaCy",
            email_hash=str(db.query(Transaction).count()),
            **values,
        ))
        db.commit()


def get_dashboard(client, headers, month="2026-10"):
    return client.get(f"/dashboard?month={month}", headers=headers).json()


# Totals

def test_only_real_spending_is_counted(client):
    user_id, asha = login_as(client, "asha@example.com")
    add(user_id, "481")
    add(user_id, "10008", type="card_bill", category="Bills")
    add(user_id, "254.50", type="refund")
    add(user_id, "190", needs_review=True)

    result = get_dashboard(client, asha)
    assert result["spent"] == "481.00"
    assert result["refunds"] == "254.50"
    assert result["needs_review"] == 1
    assert len(result["recent"]) == 1


def test_categories_start_with_the_biggest(client):
    user_id, asha = login_as(client, "asha@example.com")
    add(user_id, "100", category="Food")
    add(user_id, "200", category="Travel")
    add(user_id, "150", category="Food")

    assert get_dashboard(client, asha)["categories"] == [
        {"category": "Food", "amount": "250.00"},
        {"category": "Travel", "amount": "200.00"},
    ]


def test_first_and_last_day_belong_to_the_month(client):
    user_id, asha = login_as(client, "asha@example.com")
    for day in ["2026-09-30", "2026-10-01", "2026-10-31", "2026-11-01"]:
        add(user_id, "100", day=day)
    assert get_dashboard(client, asha)["spent"] == "200.00"


def test_six_months_are_always_returned(client):
    user_id, asha = login_as(client, "asha@example.com")
    add(user_id, "100", day="2026-08-15")
    add(user_id, "999", day="2026-04-15")

    months = get_dashboard(client, asha)["months"]
    assert [month["month"] for month in months] == [
        "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10",
    ]
    assert [Decimal(month["amount"]) for month in months] == [0, 0, 0, 100, 0, 0]


def test_last_months_can_cross_the_year():
    assert get_last_months("2026-02", 3) == ["2025-12", "2026-01", "2026-02"]


def test_only_five_recent_payments_are_returned(client):
    user_id, asha = login_as(client, "asha@example.com")
    for day in range(10, 17):
        add(user_id, "100", day=f"2026-10-{day}")

    recent = get_dashboard(client, asha)["recent"]
    assert len(recent) == 5
    assert recent[0]["transaction_date"] == "2026-10-16"


def test_empty_month_shows_zero(client):
    _, asha = login_as(client, "asha@example.com")
    result = get_dashboard(client, asha)
    assert Decimal(result["spent"]) == 0
    assert Decimal(result["refunds"]) == 0
    assert result["categories"] == []


# Safety

def test_user_sees_only_their_own_totals(client):
    user_id, _ = login_as(client, "asha@example.com")
    _, ravi = login_as(client, "ravi@example.com")
    add(user_id, "481")
    add(user_id, "50", needs_review=True)

    result = get_dashboard(client, ravi)
    assert Decimal(result["spent"]) == 0
    assert result["needs_review"] == 0
    assert result["recent"] == []


def test_login_is_required(client):
    assert client.get("/dashboard?month=2026-10").status_code == 401


@pytest.mark.parametrize("month", ["2026-13", "october", ""])
def test_wrong_month_is_rejected(client, month):
    _, asha = login_as(client, "asha@example.com")
    assert client.get(f"/dashboard?month={month}", headers=asha).status_code == 422