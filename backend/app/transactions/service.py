from app.db.models import Transaction
from app.transactions.category import find_category


def save_transaction(db, user_id, result, email_hash, use_gemini=True):
    merchant = result["merchant"][:200] if result["merchant"] else None

    if result["type"] == "card_bill":
        category = "Bills"
    else:
        category = find_category(db, user_id, merchant, use_gemini)

    transaction = Transaction(
        user_id=user_id,
        type=result["type"],
        amount=result["amount"],
        transaction_date=result["date"],
        merchant=merchant,
        category=category,
        read_by=result["read_by"],
        needs_review=result["needs_review"],
        email_hash=email_hash,
    )
    db.add(transaction)
    db.flush()  # gives the transaction its id
    return transaction