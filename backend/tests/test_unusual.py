from datetime import date
from decimal import Decimal

import pytest

from app.db.models import Transaction
from app.db.session import SessionLocal
from app.insights.unusual import find_unusual

EARLIER = ["2026-06", "2026-07", "2026-08"]


# Helper functions

def pay(month, amount, category="Travel", merchant="IndiGo"):
    return Transaction(
        merchant=merchant,
        amount=Decimal(amount),
        category=category,
        transaction_date=date.fromisoformat(f"{month}-10"),
    )


def create_history(amounts, category="Travel"):
    return [pay(month, amount, category) for month, amount in zip(EARLIER, amounts)]


def login_as(client, email):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    user_id = client.post("/auth/register", json=data).json()["id"]
    response = client.post("/auth/login", data={"username": email, "password": "mypassword1"})
    return user_id, {"Authorization": f"Bearer {response.json()['access_token']}"}


def save(user_id, payments):
    with SessionLocal() as db:
        for number, payment in enumerate(payments):
            payment.user_id = user_id
            payment.type = "transaction"
            payment.needs_review = False
            payment.read_by = "spaCy"
            payment.email_hash = str(number)
            db.add(payment)
        db.commit()


# Finding unusual spending

def test_big_increase_is_found():
    payments = create_history(["2000", "3000", "4000"])
    payments += [pay("2026-09", "1010", merchant="BMTC"), pay("2026-09", "7990")]

    assert find_unusual(payments, "2026-09", EARLIER) == [{
        "category": "Travel",
        "spent": Decimal("9000"),
        "usual": Decimal("3000"),
        "biggest_merchant": "IndiGo",
        "biggest_amount": Decimal("7990"),
    }]


@pytest.mark.parametrize(
    "history, spent",
    [
        (["3000", "3000", "3000"], "4000"),  # more than usual, but not 1.5 times
        (["20", "20", "20"], "400"),  # 20 times, but only a small amount
        (["3000", "3000", "3000"], "1000"),  # less than usual
    ],
)
def test_normal_spending_is_not_reported(history, spent):
    payments = create_history(history) + [pay("2026-09", spent)]
    assert find_unusual(payments, "2026-09", EARLIER) == []


def test_one_very_big_month_does_not_change_the_usual_amount():
    payments = create_history(["2000", "3000", "25000"]) + [pay("2026-09", "9000")]
    assert find_unusual(payments, "2026-09", EARLIER)[0]["usual"] == Decimal("3000")


def test_new_category_has_a_usual_amount_of_zero():
    result = find_unusual([pay("2026-09", "2000", "Health", "City Hospital")], "2026-09", EARLIER)
    assert result[0]["usual"] == 0


def test_biggest_increase_comes_first():
    payments = [pay("2026-09", "1000", "Food"), pay("2026-09", "5000", "Travel")]
    result = find_unusual(payments, "2026-09", EARLIER)
    assert [item["category"] for item in result] == ["Travel", "Food"]


# The API

def test_unusual_spending_is_returned(client):
    user_id, asha = login_as(client, "asha@example.com")
    save(user_id, create_history(["2000", "3000", "4000"]) + [pay("2026-09", "9000")])

    result = client.get("/insights/unusual?month=2026-09", headers=asha).json()
    assert result["enough_months"] is True
    assert result["categories"][0]["spent"] == "9000.00"


def test_three_earlier_months_are_needed(client):
    user_id, asha = login_as(client, "asha@example.com")
    save(user_id, create_history(["2000", "3000", "9000"]))

    result = client.get("/insights/unusual?month=2026-08", headers=asha).json()
    assert result == {"enough_months": False, "categories": []}


def test_user_sees_only_their_own_spending(client):
    user_id, _ = login_as(client, "asha@example.com")
    _, ravi = login_as(client, "ravi@example.com")
    save(user_id, create_history(["2000", "3000", "4000"]) + [pay("2026-09", "9000")])
    assert client.get("/insights/unusual?month=2026-09", headers=ravi).json()["categories"] == []


def test_login_is_required(client):
    assert client.get("/insights/unusual?month=2026-09").status_code == 401