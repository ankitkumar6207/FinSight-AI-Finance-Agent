from cryptography.fernet import Fernet

from app.core.config import settings


def encrypt(text):
    return Fernet(settings.encryption_key).encrypt(text.encode()).decode()


def decrypt(encrypted_text):
    return Fernet(settings.encryption_key).decrypt(encrypted_text.encode()).decode()