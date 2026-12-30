from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(320), unique=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=True)
    google_id = Column(String(255), unique=True, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (UniqueConstraint("user_id", "email_hash"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    type = Column(String(20), nullable=False)
    amount = Column(Numeric(12, 2), nullable=True)
    transaction_date = Column(Date, nullable=True)
    merchant = Column(String(200), nullable=True)
    category = Column(String(50), nullable=False)
    read_by = Column(String(20), nullable=False)
    needs_review = Column(Boolean, nullable=False)
    email_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class MerchantCategory(Base):
    __tablename__ = "merchant_categories"
    __table_args__ = (UniqueConstraint("user_id", "merchant"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    merchant = Column(String(200), nullable=False)
    category = Column(String(50), nullable=False)
    chosen_by = Column(String(20), nullable=False)

class GmailAccount(Base):
    __tablename__ = "gmail_accounts"

    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    gmail_address = Column(String(320), nullable=False)
    encrypted_token = Column(String(2000), nullable=False)
    months = Column(Integer, nullable=False)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    needs_reconnect = Column(Boolean, server_default="false", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

class Email(Base):
    __tablename__ = "emails"
    __table_args__ = (UniqueConstraint("user_id", "gmail_id"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    gmail_id = Column(String(50), nullable=False)
    message_id = Column(String(1000), nullable=True)
    sender = Column(String(320), nullable=False)
    received_at = Column(DateTime(timezone=True), nullable=False)
    type = Column(String(20), nullable=False)
    transaction_id = Column(ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)