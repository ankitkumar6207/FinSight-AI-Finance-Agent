import hashlib

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.models import Transaction, User
from app.db.session import get_db
from app.transactions.category import find_category, save_category
from app.transactions.reader import read_email
from app.transactions.schemas import (
    EmailInput,
    EmailResult,
    TransactionResponse,
    TransactionUpdate,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/from-email", response_model=EmailResult)
def add_from_email(
    data: EmailInput,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # The same email always gives the same code
    full_text = data.subject.strip() + "\n" + data.text.strip()
    email_hash = hashlib.sha256(full_text.encode()).hexdigest()

    duplicate = (
        db.query(Transaction)
        .filter(Transaction.user_id == user.id, Transaction.email_hash == email_hash)
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="This email is already saved")

    result = read_email(data.subject, data.text)
    if result["type"] not in ["transaction", "refund"]:
        return {"saved": False, "type": result["type"]}

    merchant = result["merchant"][:200] if result["merchant"] else None

    transaction = Transaction(
        user_id=user.id,
        type=result["type"],
        amount=result["amount"],
        transaction_date=result["date"],
        merchant=merchant,
        category=find_category(db, user.id, merchant),
        read_by=result["read_by"],
        needs_review=result["needs_review"],
        email_hash=email_hash,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    return {"saved": True, "type": transaction.type, "transaction": transaction}


@router.get("", response_model=list[TransactionResponse])
def get_transactions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Transaction)
        .filter(Transaction.user_id == user.id)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .all()
    )


@router.patch("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: int,
    data: TransactionUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transaction = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.user_id == user.id)
        .first()
    )
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")

    # Change only the fields the user sent
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(transaction, field, value)

    transaction.read_by = "user"
    transaction.needs_review = (
        transaction.amount is None
        or transaction.transaction_date is None
        or transaction.merchant is None
    )

    # Remember the user's choice for this shop
    if data.category and transaction.merchant:
        save_category(db, user.id, transaction.merchant, data.category, "user")

    db.commit()
    db.refresh(transaction)
    return transaction