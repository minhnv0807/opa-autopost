"""Fernet encryption for Facebook Page access tokens.

IMPORTANT: When sharing the DB with Design Super Powers, use the SAME
encryption_key value, otherwise tokens written by one project cannot be
decrypted by the other.
"""
from cryptography.fernet import Fernet

from app.config import settings


def get_fernet() -> Fernet:
    if not settings.encryption_key:
        raise RuntimeError(
            "ENCRYPTION_KEY is not set. Generate one with "
            "`python -c \"from cryptography.fernet import Fernet; "
            'print(Fernet.generate_key().decode())"`'
        )
    return Fernet(settings.encryption_key.encode())


def encrypt_api_key(plain_key: str) -> str:
    return get_fernet().encrypt(plain_key.encode()).decode()


def decrypt_api_key(encrypted_key: str) -> str:
    return get_fernet().decrypt(encrypted_key.encode()).decode()


def mask_api_key(plain_key: str) -> str:
    if len(plain_key) <= 8:
        return "****"
    return f"{plain_key[:4]}...****{plain_key[-4:]}"
