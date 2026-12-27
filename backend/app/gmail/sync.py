import hashlib
from datetime import datetime, timedelta, timezone

from app.db.models import Email
from app.gmail.messages import find_message_ids, get_message, read_message
from app.transactions.reader import read_email
from app.transactions.service import save_transaction

MAX_EMAILS = 200
INDIA = timezone(timedelta(hours=5, minutes=30))

SEARCH = (
    '(debited OR credited OR refund OR refunded OR spent OR "payment successful" '
    'OR "payment received" OR "you paid" OR "paid to" OR "transaction alert" OR "amount paid")'
)


def create_query(months):
    start = datetime.now(timezone.utc) - timedelta(days=30 * months)
    return f"{SEARCH} after:{int(start.timestamp())}"


def save_email(db, user_id, message):
    # Real emails are never sent to Gemini
    result = read_email(message["subject"], message["text"], use_gemini=False)

    email = Email(
        user_id=user_id,
        gmail_id=message["gmail_id"],
        message_id=message["message_id"],
        sender=message["sender"],
        received_at=message["received_at"],
        type=result["type"],
    )

    if result["type"] in ["transaction", "refund"]:
        # If the email has no date, use the day it arrived
        if result["date"] is None:
            result["date"] = message["received_at"].astimezone(INDIA).date()

        email_hash = hashlib.sha256(f"gmail:{message['gmail_id']}".encode()).hexdigest()
        transaction = save_transaction(db, user_id, result, email_hash, use_gemini=False)
        email.transaction_id = transaction.id

    db.add(email)
    db.commit()
    return result


def sync_emails(db, account, access_token):
    user_id = account.user_id
    found = find_message_ids(access_token, create_query(account.months))

    # Skip the emails we have already read
    rows = db.query(Email.gmail_id).filter(Email.user_id == user_id).all()
    already_read = {row.gmail_id for row in rows}
    new_ids = [gmail_id for gmail_id in found if gmail_id not in already_read]

    saved = 0
    needs_review = 0

    for gmail_id in new_ids[:MAX_EMAILS]:
        message = read_message(get_message(access_token, gmail_id))
        result = save_email(db, user_id, message)

        if result["type"] in ["transaction", "refund"]:
            saved += 1
            needs_review += result["needs_review"]

    account.last_synced_at = datetime.now(timezone.utc)
    db.commit()

    read = min(len(new_ids), MAX_EMAILS)
    return {
        "read": read,
        "saved": saved,
        "needs_review": needs_review,
        "remaining": len(new_ids) - read,
    }