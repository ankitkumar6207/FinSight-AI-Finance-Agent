from datetime import datetime
from typing import Literal

from pydantic import BaseModel

# How far back we may read
Months = Literal[1, 3, 6, 12]


class ConnectUrlRequest(BaseModel):
    months: Months = 1


class ConnectUrlResponse(BaseModel):
    url: str


class ConnectRequest(BaseModel):
    code: str
    state: str


class MonthsUpdate(BaseModel):
    months: Months


class GmailStatus(BaseModel):
    connected: bool
    gmail_address: str | None = None
    months: int | None = None
    last_synced_at: datetime | None = None
    needs_reconnect: bool = False


class SyncResult(BaseModel):
    read: int
    saved: int
    joined: int
    needs_review: int
    remaining: int