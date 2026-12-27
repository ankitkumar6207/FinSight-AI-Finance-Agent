import requests
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session


from app.auth.dependencies import get_current_user
from app.core.encryption import decrypt, encrypt
from app.db.models import GmailAccount, User
from app.db.session import get_db
from app.gmail.google import (
    SCOPE,
    cancel_access,
    create_connect_url,
    get_gmail_address,
    get_tokens,
    read_state,
    get_access_token,
)
from app.gmail.schemas import (
    ConnectRequest,
    ConnectUrlRequest,
    ConnectUrlResponse,
    GmailStatus,
    MonthsUpdate,
    SyncResult,
)
from cryptography.fernet import InvalidToken
from app.gmail.sync import sync_emails

router = APIRouter(prefix="/gmail", tags=["gmail"])


def get_account(db, user):
    return db.query(GmailAccount).filter(GmailAccount.user_id == user.id).first()


def get_account_or_404(db, user):
    account = get_account(db, user)
    if account is None:
        raise HTTPException(status_code=404, detail="Gmail is not connected")
    return account


def create_status(account):
    return {
        "connected": True,
        "gmail_address": account.gmail_address,
        "months": account.months,
        "last_synced_at": account.last_synced_at,
    }


@router.get("", response_model=GmailStatus)
def get_status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = get_account(db, user)
    if account is None:
        return {"connected": False}
    return create_status(account)


@router.post("/connect-url", response_model=ConnectUrlResponse)
def get_connect_url(data: ConnectUrlRequest, user: User = Depends(get_current_user)):
    return {"url": create_connect_url(user.id, data.months)}


@router.post("/connect", response_model=GmailStatus)
def connect(
    data: ConnectRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # The person who started must be the person who is logged in now
    user_id, months = read_state(data.state)
    if user_id != user.id:
        raise HTTPException(status_code=400, detail="This link has expired. Please try again.")

    try:
        tokens = get_tokens(data.code)
        if SCOPE not in tokens.get("scope", "") or "refresh_token" not in tokens:
            raise HTTPException(status_code=400, detail="Please allow FinSight to read your emails")
        gmail_address = get_gmail_address(tokens["access_token"])
    except requests.RequestException as error:
        print(f"Google error: {error}")
        raise HTTPException(status_code=400, detail="Could not connect Gmail. Please try again.")

    account = get_account(db, user)
    if account is None:
        account = GmailAccount(user_id=user.id)
        db.add(account)

    # A different Gmail has not been read yet
    if account.gmail_address != gmail_address:
        account.last_synced_at = None

    account.gmail_address = gmail_address
    account.encrypted_token = encrypt(tokens["refresh_token"])
    account.months = months
    db.commit()

    return create_status(account)


@router.patch("", response_model=GmailStatus)
def change_months(
    data: MonthsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = get_account_or_404(db, user)
    account.months = data.months
    db.commit()
    return create_status(account)


@router.delete("", status_code=204)
def disconnect(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = get_account_or_404(db, user)

    try:
        cancel_access(decrypt(account.encrypted_token))
    except Exception as error:
        # Delete our copy even if Google can't be reached
        print(f"Google error: {type(error).__name__}")

    db.delete(account)
    db.commit()

@router.post("/sync", response_model=SyncResult)
def sync(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = get_account_or_404(db, user)

    try:
        access_token = get_access_token(decrypt(account.encrypted_token))
    except (InvalidToken, requests.HTTPError) as error:
        print(f"Google error: {type(error).__name__}")
        raise HTTPException(status_code=400, detail="Please disconnect and connect Gmail again")
    except requests.RequestException:
        raise HTTPException(status_code=400, detail="Can't reach Google. Please try again.")

    try:
        return sync_emails(db, account, access_token)
    except requests.RequestException as error:
        # Emails read so far are already saved
        print(f"Gmail error: {type(error).__name__}")
        raise HTTPException(status_code=400, detail="Gmail stopped responding. Please sync again.")