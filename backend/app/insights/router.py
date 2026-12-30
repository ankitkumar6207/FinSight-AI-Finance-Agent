from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.dashboard.router import get_last_months
from app.db.models import Transaction, User
from app.db.session import get_db
from app.insights.forecast import FORECAST_MONTHS, create_forecast
from app.insights.schemas import ForecastResponse, SubscriptionsResponse, UnusualResponse
from app.insights.subscriptions import find_subscriptions
from app.insights.unusual import MIN_MONTHS, find_unusual

router = APIRouter(prefix="/insights", tags=["insights"])

INDIA = timezone(timedelta(hours=5, minutes=30))


def get_payments(db, user):
    # Refunds, card bills and rows that need review are left out
    return (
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


@router.get("/subscriptions", response_model=SubscriptionsResponse)
def get_subscriptions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subscriptions = find_subscriptions(get_payments(db, user), datetime.now(INDIA).date())

    return {
        "monthly_total": sum(item["amount"] for item in subscriptions if item["active"]),
        "subscriptions": subscriptions,
    }


@router.get("/unusual", response_model=UnusualResponse)
def get_unusual(
    month: str = Query(pattern=r"^20\d{2}-(0[1-9]|1[0-2])$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payments = get_payments(db, user)
    if not payments:
        return {"enough_months": False, "categories": []}

    # Up to 6 earlier months, but not the months before the first payment
    first_month = min(payment.transaction_date for payment in payments).strftime("%Y-%m")
    earlier_months = [name for name in get_last_months(month, 7)[:-1] if name >= first_month]

    if len(earlier_months) < MIN_MONTHS:
        return {"enough_months": False, "categories": []}
    return {"enough_months": True, "categories": find_unusual(payments, month, earlier_months)}


@router.get("/forecast", response_model=ForecastResponse)
def get_forecast(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    month = datetime.now(INDIA).strftime("%Y-%m")

    totals = defaultdict(Decimal)
    for payment in get_payments(db, user):
        totals[payment.transaction_date.strftime("%Y-%m")] += payment.amount

    # Up to 12 finished months. This month is not finished, so it is not used
    first_month = min(totals, default=month)
    finished = [name for name in get_last_months(month, 13)[:-1] if name >= first_month]
    amounts = [totals[name] for name in finished]

    return {
        "month": month,
        "spent": totals[month],
        # The last 5 finished months, for the chart
        "history": [{"month": name, "amount": totals[name]} for name in finished[-5:]],
        "forecast": create_forecast(amounts) if len(amounts) >= FORECAST_MONTHS else None,
    }