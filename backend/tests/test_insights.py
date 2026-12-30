from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.db.models import Transaction
from app.db.session import SessionLocal
from app.insights.subscriptions import add_one_month, find_subscriptions

TODAY = date(2026, 10, 20)
MONTHLY = ["2026-08-05", "2026-09-05", "2026-10-05"]


# Helper functions

def create_payments(days, amounts=None, merchant="StreamApp"):
    amounts = amounts or ["499"] * len(days)
    return [
        Transaction(merchant=merchant, amount=Decimal(amount), transaction_date=date.fromisoformat(day))
        for day, amount in zip(days, amounts)
    ]


def login_as(client, email):
    data = {"full_name": "Test", "email": email, "password": "mypassword1"}
    user_id = client.post("/auth/register", json=data).json()["id"]
    response = client.post("/auth/login", data={"username": email, "password": "mypassword1"})
    return user_id, {"Authorization": f"Bearer {response.json()['access_token']}"}


def save_monthly_payments(user_id, merchant="StreamApp", **changes):
    # Payments 70, 40 and 10 days ago
    values = {"type": "transaction", "needs_review": False, **changes}
    with SessionLocal() as db:
        for days in [70, 40, 10]:
            db.add(Transaction(
                user_id=user_id,
                merchant=merchant,
                amount=Decimal("499"),
                transaction_date=date.today() - timedelta(days=days),
                category="Subscription",
                read_by="spaCy",
                email_hash=f"{merchant}-{days}",
                **values,
            ))
        db.commit()


# Finding subscriptions

def test_monthly_payment_is_a_subscription():
    assert find_subscriptions(create_payments(MONTHLY), TODAY) == [{
        "merchant": "StreamApp",
        "amount": Decimal("499"),
        "last_date": date(2026, 10, 5),
        "next_date": date(2026, 11, 5),
         "days_left": 16,
        "active": True,
        "payments": [
            {"date": date(2026, 8, 5), "amount": Decimal("499")},
            {"date": date(2026, 9, 5), "amount": Decimal("499")},
            {"date": date(2026, 10, 5), "amount": Decimal("499")},
        ],
    }]

def test_only_the_last_six_payments_are_returned():
    days = [f"2026-{month:02d}-05" for month in range(3, 11)]
    payments = find_subscriptions(create_payments(days), TODAY)[0]["payments"]
    assert len(payments) == 6
    assert payments[-1]["date"] == date(2026, 10, 5)


def test_small_price_change_is_allowed():
    payments = create_payments(MONTHLY, ["499", "499", "529"])
    assert find_subscriptions(payments, TODAY)[0]["amount"] == Decimal("529")


@pytest.mark.parametrize(
    "days, amounts",
    [
        (["2026-09-05", "2026-10-05"], None),  # only two payments
        (["2026-10-01", "2026-10-08", "2026-10-15"], None),  # every week
        (["2026-08-05", "2026-09-05", "2026-10-18"], None),  # one gap is too long
        (MONTHLY, ["395", "619", "8725"]),  # very different amounts
    ],
)
def test_other_payments_are_not_subscriptions(days, amounts):
    assert find_subscriptions(create_payments(days, amounts), TODAY) == []


def test_shop_name_can_have_capital_letters():
    payments = create_payments(MONTHLY)
    payments[0].merchant = "STREAMAPP"
    assert len(find_subscriptions(payments, TODAY)) == 1


def test_different_shops_are_not_mixed():
    payments = create_payments(MONTHLY[:2]) + create_payments(MONTHLY[2:], merchant="TuneBox")
    assert find_subscriptions(payments, TODAY) == []


def test_old_subscription_may_have_stopped():
    assert find_subscriptions(create_payments(MONTHLY), date(2026, 12, 20))[0]["active"] is False


@pytest.mark.parametrize(
    "day, expected",
    [("2026-10-05", "2026-11-05"), ("2026-12-15", "2027-01-15"), ("2027-01-31", "2027-02-28")],
)
def test_one_month_is_added(day, expected):
    assert add_one_month(date.fromisoformat(day)) == date.fromisoformat(expected)


# The API

def test_monthly_total_is_returned(client):
    user_id, asha = login_as(client, "asha@example.com")
    save_monthly_payments(user_id)
    save_monthly_payments(user_id, merchant="TuneBox")

    result = client.get("/insights/subscriptions", headers=asha).json()
    assert result["monthly_total"] == "998.00"
    assert len(result["subscriptions"]) == 2


@pytest.mark.parametrize("changes", [{"type": "card_bill"}, {"type": "refund"}, {"needs_review": True}])
def test_only_checked_payments_are_used(client, changes):
    user_id, asha = login_as(client, "asha@example.com")
    save_monthly_payments(user_id, **changes)
    assert client.get("/insights/subscriptions", headers=asha).json()["subscriptions"] == []


def test_user_sees_only_their_own_subscriptions(client):
    user_id, _ = login_as(client, "asha@example.com")
    _, ravi = login_as(client, "ravi@example.com")
    save_monthly_payments(user_id)
    assert client.get("/insights/subscriptions", headers=ravi).json()["subscriptions"] == []


def test_login_is_required(client):
    assert client.get("/insights/subscriptions").status_code == 401