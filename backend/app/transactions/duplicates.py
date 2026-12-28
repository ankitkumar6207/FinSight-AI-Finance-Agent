from datetime import timedelta
from decimal import Decimal

from app.db.models import Email, Transaction
from app.transactions.category import find_category


def is_same_payment(senders, sender, payment_type):
    # One payment comes from one bank. So two bank emails are two payments
    if "bank" in sender:
        return not any("bank" in other for other in senders)

    # A shop sends many emails about one refund, but only one about a payment
    return payment_type == "refund" or sender not in senders


def find_duplicate(db, user_id, result, sender):
    if result["amount"] is None:
        return None

    # A refund takes a few days, and shops sometimes round the amount
    is_refund = result["type"] == "refund"
    days = timedelta(days=7 if is_refund else 1)
    difference = Decimal(1 if is_refund else 0)

    matches = (
        db.query(Transaction)
        .filter(
            Transaction.user_id == user_id,
            Transaction.type == result["type"],
            Transaction.amount.between(result["amount"] - difference, result["amount"] + difference),
            Transaction.transaction_date.between(result["date"] - days, result["date"] + days),
        )
        .order_by(Transaction.id)
        .all()
    )

    for transaction in matches:
        emails = db.query(Email.sender).filter(Email.transaction_id == transaction.id).all()
        senders = [email.sender for email in emails]
        if is_same_payment(senders, sender, result["type"]):
            return transaction
    return None


def add_missing_details(db, transaction, result):
    # The second email may have the shop name that the first one did not have
    if transaction.needs_review and not result["needs_review"]:
        transaction.merchant = result["merchant"]
        transaction.category = find_category(db, transaction.user_id, result["merchant"], use_gemini=False)
        transaction.needs_review = False