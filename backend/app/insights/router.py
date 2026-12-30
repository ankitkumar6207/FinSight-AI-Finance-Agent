from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.models import Transaction, User
from app.db.session import get_db
from app.insights.schemas import SubscriptionsResponse
from app.insights.subscriptions import find_subscriptions

router = APIRouter(prefix="/insights", tags=["insights"])

INDIA = timezone(timedelta(hours=5, minutes=30))


@router.get("/subscriptions", response_model=SubscriptionsResponse)
def get_subscriptions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Refunds, card bills and rows that need review are left out
    payments = (
        db.query(Transaction)
        .filter(
            Transaction.user_id == user.id,
            Transaction.type == "transaction",
            Transaction.needs_review.is_(False),
            Transaction.merchant.is_not(None),
            Transaction.amount.is_not(None),
            Transaction.transaction_date.is_not(None),
        )
        .all()
    )
    subscriptions = find_subscriptions(payments, datetime.now(INDIA).date())

    return {
        "monthly_total": sum(item["amount"] for item in subscriptions if item["active"]),
        "subscriptions": subscriptions,
    }