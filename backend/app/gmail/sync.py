import hashlib
from datetime import datetime, timedelta, timezone

import requests
from cryptography.fernet import InvalidToken

from app.core.encryption import decrypt
from app.db.models import Email, Transaction
from app.gmail.google import get_access_token
from app.gmail.lock import finish_sync, start_sync
from app.gmail.messages import find_message_ids, get_message, read_message
from app.transactions.duplicates import add_missing_details, find_duplicate
from app.transactions.reader import read_email
from app.transactions.rules import SAVED_TYPES
from app.transactions.service import save_transaction

MAX_EMAILS = 200
INDIA = timezone(timedelta(hours=5, minutes=30))

SEARCH = (
    '(debited OR credited OR refund OR refunded OR spent OR "payment successful" '
    'OR "payment received" OR "you paid" OR "paid to" OR "transaction alert" OR "amount paid")'
)


class AlreadySyncing(Exception):
    pass


class ReconnectNeeded(Exception):
    pass


def create_query(months):
    start = datetime.now(timezone.utc) - timedelta(days=30 * months)
    return f"{SEARCH} after:{int(start.timestamp())}"


def save_email(db, user_id, message):
    # Real emails are never sent to Gemini
    result = read_email(
        message["subject"],
        message["text"],
        use_gemini=False,
        sender=message["sender"],
        sender_name=message["sender_name"],
        received_on=message["received_at"].astimezone(INDIA).date(),
    )

    email = Email(
        user_id=user_id,
        gmail_id=message["gmail_id"],
        message_id=message["message_id"],
        sender=message["sender"],
        received_at=message["received_at"],
        type=result["type"],
    )

    if result["type"] in SAVED_TYPES:
        email_hash = hashlib.sha256(f"gmail:{message['gmail_id']}".encode()).hexdigest()

        # If this payment is already saved, use it again instead of adding it twice
        transaction = (
            db.query(Transaction)
            .filter(Transaction.user_id == user_id, Transaction.email_hash == email_hash)
            .first()
        )
        if transaction is None:
            # The bank and the shop may both send an email about one payment
            transaction = find_duplicate(db, user_id, result, message["sender"])
            if transaction:
                add_missing_details(db, transaction, result)
                result["joined"] = True

        if transaction is None:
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
    joined = 0
    needs_review = 0

    for gmail_id in new_ids[:MAX_EMAILS]:
        message = read_message(get_message(access_token, gmail_id))
        result = save_email(db, user_id, message)

        if result.get("joined"):
            joined += 1
        elif result["type"] in SAVED_TYPES:
            saved += 1
            needs_review += result["needs_review"]

    account.last_synced_at = datetime.now(timezone.utc)
    db.commit()

    read = min(len(new_ids), MAX_EMAILS)
    return {
        "read": read,
        "saved": saved,
        "joined": joined,
        "needs_review": needs_review,
        "remaining": len(new_ids) - read,
    }


def open_gmail(db, account):
    try:
        return get_access_token(decrypt(account.encrypted_token))
    except InvalidToken:
        pass
    except requests.HTTPError as error:
        # 400 and 401 mean Google ended our access. Other errors are only temporary
        if error.response.status_code not in [400, 401]:
            raise

    account.needs_reconnect = True
    db.commit()
    raise ReconnectNeeded


def sync_account(db, account):
    # Used by both the Sync now button and the worker
    user_id = account.user_id
    if not start_sync(user_id):
        raise AlreadySyncing

    try:
        return sync_emails(db, account, open_gmail(db, account))
    finally:
        # Runs even after an error, so the user can sync again
        finish_sync(user_id)