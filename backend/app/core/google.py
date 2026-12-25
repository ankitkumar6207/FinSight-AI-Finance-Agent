from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests
from google.oauth2 import id_token

from app.core.config import settings


def verify_google_token(token):
    try:
        info = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            settings.google_client_id,
            clock_skew_in_seconds=10,
        )
    except (ValueError, GoogleAuthError):
        return None

    if not info.get("email_verified"):
        return None

    return info