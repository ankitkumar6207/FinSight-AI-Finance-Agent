from datetime import datetime
from decimal import Decimal

import pytest

from app.dashboard.router import get_last_months
from app.db.models import Transaction
from app.db.session import SessionLocal
from app.insights.forecast import average, create_forecast, get_error, last_month, weighted_average
from app.insights.router import INDIA


# Helper functions

def money(*amounts):
    return [Decimal(amount) for amount in amounts]


def login_as(client, email):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    user_id = client.post("/auth/register", json=data).json()["id"]
    response = client.post("/auth/login", data={"username": email, "password": "mypassword1"})
    return user_id, {"Authorization": f"Bearer {response.json()['access_token']}"}


def save_months(user_id, amounts):
    # The last amount is for this month, and the others are for the months before it
    this_month = datetime.now(INDIA).strftime("%Y-%m")
    months = get_last_months(this_month, len(amounts))

    with SessionLocal() as db:
        for month, amount in zip(months, amounts):
            db.add(Transaction(
                user_id=user_id,
                type="transaction",
                merchant="Loom Store",
                amount=Decimal(amount),
                transaction_date=datetime.strptime(f"{month}-01", "%Y-%m-%d").date(),
                category="Shopping",
                read_by="spaCy",
                needs_review=False,
                email_hash=month,
            ))
        db.commit()


# The three methods

@pytest.mark.parametrize(
    "method, expected",
    [(last_month, "12000"), (average, "12000"), (weighted_average, "12333.33")],
)
def test_each_method_gives_its_estimate(method, expected):
    estimate = method(money(10000, 14000, 12000))
    assert round(estimate, 2) == Decimal(expected)


def test_error_is_the_average_difference():
    # It estimates 300 for a real 400, and 400 for a real 700
    assert get_error(last_month, money(100, 200, 300, 400, 700)) == Decimal(200)


# Choosing the best method

def test_last_month_is_best_when_spending_keeps_growing():
    assert create_forecast(money(100, 200, 300, 400, 500, 600))["best_method"] == "Same as last month"


def test_average_is_best_when_spending_goes_up_and_down():
    forecast = create_forecast(money(100, 200, 300, 200, 300, 100, 200, 300))
    assert forecast["best_method"] == "Average of 3 months"


def test_range_uses_the_past_error_and_is_never_below_zero():
    forecast = create_forecast(money(100, 100, 100, 5000, 100, 100))
    assert forecast["low"] == 0
    assert forecast["high"] > forecast["expected"]


# The API

def test_this_month_is_not_used_for_the_estimate(client):
    user_id, asha = login_as(client, "asha@example.com")
    save_months(user_id, [1000, 1000, 1000, 1000, 1000, 50])

    result = client.get("/insights/forecast", headers=asha).json()
    assert result["spent"] == "50.00"
    assert result["forecast"]["expected"] == "1000"
    assert len(result["history"]) == 5
    assert result["month"] not in [item["month"] for item in result["history"]]


def test_five_finished_months_are_needed(client):
    user_id, asha = login_as(client, "asha@example.com")
    save_months(user_id, [1000, 1000, 1000, 1000, 50])
    assert client.get("/insights/forecast", headers=asha).json()["forecast"] is None


def test_user_without_payments_gets_no_forecast(client):
    _, asha = login_as(client, "asha@example.com")
    result = client.get("/insights/forecast", headers=asha).json()
    assert Decimal(result["spent"]) == 0
    assert result["forecast"] is None


def test_user_sees_only_their_own_forecast(client):
    user_id, _ = login_as(client, "asha@example.com")
    _, ravi = login_as(client, "ravi@example.com")
    save_months(user_id, [1000] * 6)
    assert client.get("/insights/forecast", headers=ravi).json()["forecast"] is None


def test_login_is_required(client):
    assert client.get("/insights/forecast").status_code == 401