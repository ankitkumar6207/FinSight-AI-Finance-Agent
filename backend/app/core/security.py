from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

password_hash = PasswordHash.recommended()


def hash_password(password):
    return password_hash.hash(password)


def verify_password(password, hashed_password):
    return password_hash.verify(password, hashed_password)


def create_token(user_id):
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.token_expire_minutes)
    data = {"sub": str(user_id), "exp": expire}
    return jwt.encode(data, settings.jwt_secret_key, algorithm="HS256")


def get_user_id_from_token(token):
    try:
        data = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        return int(data["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None