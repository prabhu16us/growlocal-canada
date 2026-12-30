import base64
import hashlib

from cryptography.fernet import Fernet

from app.core.config import get_settings


def _get_fernet() -> Fernet:
    """Derive a deterministic 32-byte Fernet key from SECRET_KEY."""
    secret = get_settings().secret_key.encode("utf-8")
    digest = hashlib.sha256(secret).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt an OAuth access/refresh token for at-rest database storage."""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt an OAuth token from database storage."""
    return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
