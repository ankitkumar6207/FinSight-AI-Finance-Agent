from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import jwt
import requests

from app.core.config import settings

LOGIN_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
PROFILE_URL = "https://gmail.googleapis.com/gmail/v1/users/me/profile"

# Read-only: we can't send or delete emails
SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
REDIRECT_URI = f"{settings.frontend_url}/gmail/callback"


def create_state(user_id, months):
    # A signed note that says who started this. It works for 10 minutes
    data = {
        "gmail_user_id": user_id,
        "months": months,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
    }
    return jwt.encode(data, settings.jwt_secret_key, algorithm="HS256")


def read_state(state):
    try:
        data = jwt.decode(state, settings.jwt_secret_key, algorithms=["HS256"])
        return data["gmail_user_id"], data["months"]
    except (jwt.InvalidTokenError, KeyError):
        return None, None


def create_connect_url(user_id, months):
    options = {
        "client_id": settings.google_client_id,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",  # gives us a refresh token
        "prompt": "consent select_account",
        "state": create_state(user_id, months),
    }
    return f"{LOGIN_URL}?{urlencode(options)}"


def get_tokens(code):
    data = {
        "code": code,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code",
    }
    response = requests.post(TOKEN_URL, data=data, timeout=10)
    response.raise_for_status()
    return response.json()

def get_access_token(refresh_token):
    data = {
        "refresh_token": refresh_token,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "grant_type": "refresh_token",
    }
    response = requests.post(TOKEN_URL, data=data, timeout=10)
    response.raise_for_status()
    return response.json()["access_token"]

def get_gmail_address(access_token):
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(PROFILE_URL, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()["emailAddress"]


def cancel_access(refresh_token):
    requests.post(REVOKE_URL, data={"token": refresh_token}, timeout=10)