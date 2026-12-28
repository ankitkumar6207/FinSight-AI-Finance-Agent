from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.db.models import Email, Transaction, User
from app.db.session import SessionLocal
from app.gmail.sync import save_email

BANK = "alerts@axis.bank.in"
OTHER_BANK = "alerts@hdfcbank.bank.in"
SHOP = "orders@loom.example"


@pytest.fixture
def db(client):
    with SessionLocal() as session:
        session.add(User(full_name="Asha", email="asha@example.com"))
        session.commit()
        yield session


def save(db, monkeypatch, sender, amount="500", day=6, payment_type="transaction", **changes):
    result = {
        "type": payment_type,
        "amount": Decimal(amount),
        "date": date(2026, 10, day),
        "merchant": "Loom Store",
        "read_by": "spaCy",
        "needs_review": False,
        **changes,
    }
    monkeypatch.setattr("app.gmail.sync.read_email", lambda subject, text, **details: dict(result))

    message = {
        "gmail_id": str(db.query(Email).count()),
        "message_id": None,
        "sender": sender,
        "sender_name": "",
        "subject": "",
        "text": "",
        "received_at": datetime(2026, 10, day, tzinfo=timezone.utc),
    }
    save_email(db, db.query(User).first().id, message)


def test_bank_and_shop_emails_become_one_payment(db, monkeypatch):
    save(db, monkeypatch, BANK)
    save(db, monkeypatch, SHOP, day=7)
    assert db.query(Transaction).count() == 1
    assert db.query(Email).count() == 2


@pytest.mark.parametrize("second", [BANK, OTHER_BANK])
def test_two_bank_emails_are_two_payments(db, monkeypatch, second):
    save(db, monkeypatch, BANK)
    save(db, monkeypatch, second)
    assert db.query(Transaction).count() == 2


@pytest.mark.parametrize(
    "changes", [{"amount": "501"}, {"day": 9}, {"payment_type": "refund"}]
)
def test_different_payments_are_not_joined(db, monkeypatch, changes):
    save(db, monkeypatch, BANK)
    save(db, monkeypatch, SHOP, **changes)
    assert db.query(Transaction).count() == 2


def test_two_payments_with_two_emails_each(db, monkeypatch):
    for sender in [BANK, BANK, SHOP, SHOP]:
        save(db, monkeypatch, sender)
    assert db.query(Transaction).count() == 2


def test_many_emails_about_one_refund(db, monkeypatch):
    save(db, monkeypatch, SHOP, amount="254.50", payment_type="refund")
    save(db, monkeypatch, SHOP, amount="254.50", day=8, payment_type="refund")
    save(db, monkeypatch, "no-reply@razorpay.com", amount="254", day=8, payment_type="refund")
    assert db.query(Transaction).count() == 1


def test_second_email_gives_the_missing_shop(db, monkeypatch):
    save(db, monkeypatch, BANK, merchant=None, needs_review=True)
    save(db, monkeypatch, SHOP)

    transaction = db.query(Transaction).one()
    assert transaction.merchant == "Loom Store"
    assert transaction.needs_review is False


def test_deleted_payment_does_not_come_back(db, monkeypatch):
    save(db, monkeypatch, BANK)
    db.delete(db.query(Transaction).one())
    db.commit()

    # The email is still marked as read, so sync skips it
    assert db.query(Email).one().transaction_id is None