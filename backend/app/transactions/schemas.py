from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["Food", "Shopping", "Travel", "Subscription", "Bills", "Health", "Other"]


class EmailInput(BaseModel):
    subject: str = Field(default="", max_length=500)
    text: str = Field(min_length=1, max_length=10000)


class TransactionUpdate(BaseModel):
    type: Literal["transaction", "refund", "card_bill"] | None = None
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    transaction_date: date | None = None
    merchant: str | None = Field(default=None, min_length=1, max_length=200)
    category: Category | None = None


class TransactionResponse(BaseModel):
    id: int
    type: str
    amount: Decimal | None
    transaction_date: date | None
    merchant: str | None
    category: str
    read_by: str
    needs_review: bool


class EmailResult(BaseModel):
    saved: bool
    type: str
    transaction: TransactionResponse | None = None