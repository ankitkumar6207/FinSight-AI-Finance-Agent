from decimal import Decimal

from pydantic import BaseModel

from app.transactions.schemas import TransactionResponse


class CategoryTotal(BaseModel):
    category: str
    amount: Decimal


class MonthTotal(BaseModel):
    month: str
    amount: Decimal


class DashboardResponse(BaseModel):
    spent: Decimal
    refunds: Decimal
    needs_review: int
    categories: list[CategoryTotal]
    months: list[MonthTotal]
    recent: list[TransactionResponse]