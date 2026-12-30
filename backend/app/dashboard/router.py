from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.dashboard.schemas import DashboardResponse
from app.db.models import Transaction, User
from app.db.session import get_db

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

# Changes a date like 2026-10-08 into its month, 2026-10
MONTH = func.to_char(Transaction.transaction_date, "YYYY-MM")


def get_last_months(month, count):
    # For "2026-02" and 3, this gives ["2025-12", "2026-01", "2026-02"]
    year, number = map(int, month.split("-"))
    months = []

    for _ in range(count):
        months.append(f"{year}-{number:02d}")
        number -= 1
        if number == 0:
            year -= 1
            number = 12

    return months[::-1]


@router.get("", response_model=DashboardResponse)
def get_dashboard(
    month: str = Query(pattern=r"^20\d{2}-(0[1-9]|1[0-2])$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mine = Transaction.user_id == user.id
    checked = Transaction.needs_review.is_(False)
    total = func.coalesce(func.sum(Transaction.amount), 0)  # 0 when there are no rows

    # Card bills are not spending, because their purchases are already counted
    payments = [mine, checked, Transaction.type == "transaction"]
    refunds = [mine, checked, Transaction.type == "refund"]

    categories = (
        db.query(Transaction.category, total.label("amount"))
        .filter(*payments, MONTH == month)
        .group_by(Transaction.category)
        .order_by(total.desc())
        .all()
    )

    last_months = get_last_months(month, 6)
    rows = (
        db.query(MONTH.label("month"), total.label("amount"))
        .filter(*payments, MONTH.in_(last_months))
        .group_by("month")
        .all()
    )
    amounts = {row.month: row.amount for row in rows}

    recent = (
        db.query(Transaction)
        .filter(*payments, MONTH == month)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(5)
        .all()
    )

    return {
        "spent": amounts.get(month, 0),
        "refunds": db.query(total).filter(*refunds, MONTH == month).scalar(),
        "needs_review": db.query(Transaction)
        .filter(mine, Transaction.needs_review, MONTH == month)
        .count(),
        "categories": [{"category": row.category, "amount": row.amount} for row in categories],
        # A month without payments is shown as 0
        "months": [{"month": name, "amount": amounts.get(name, 0)} for name in last_months],
        "recent": recent,
    }