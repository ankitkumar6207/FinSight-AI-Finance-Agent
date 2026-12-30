from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.dashboard.schemas import MonthTotal


class PastPayment(BaseModel):
    date: date
    amount: Decimal


class Subscription(BaseModel):
    merchant: str
    amount: Decimal
    last_date: date
    next_date: date
    days_left: int
    active: bool
    payments: list[PastPayment]


class SubscriptionsResponse(BaseModel):
    monthly_total: Decimal
    subscriptions: list[Subscription]


class UnusualCategory(BaseModel):
    category: str
    spent: Decimal
    usual: Decimal
    biggest_merchant: str | None
    biggest_amount: Decimal


class UnusualResponse(BaseModel):
    enough_months: bool
    categories: list[UnusualCategory]

class MethodError(BaseModel):
    name: str
    error: Decimal


class ForecastDetails(BaseModel):
    expected: Decimal
    low: Decimal
    high: Decimal
    best_method: str
    methods: list[MethodError]


class ForecastResponse(BaseModel):
    month: str
    spent: Decimal
    history: list[MonthTotal]
    forecast: ForecastDetails | None