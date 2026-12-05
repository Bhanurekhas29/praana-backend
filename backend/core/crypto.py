"""
Encryption for secrets kept in the database (such as the Gmail app password).
Fernet = AES-128 in CBC mode with an HMAC, so a changed or forged value is rejected, not just unreadable.

The key is FIELD_ENCRYPTION_KEY if set (generate one with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"),
otherwise it is derived from SECRET_KEY. Either way: if the key is lost or changed, saved secrets cannot be read and must be typed in again.
"""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def _fernet():
    key = getattr(settings, "FIELD_ENCRYPTION_KEY", "")
    if key:
        return Fernet(key.encode())
    derived = hashlib.sha256(("praana-fields:" + settings.SECRET_KEY).encode()).digest()
    return Fernet(base64.urlsafe_b64encode(derived))


def encrypt(text):
    return _fernet().encrypt(text.encode()).decode()


def decrypt(token):
    """The original text, or None if the value is empty, was made with another key, or was tampered with."""
    if not token:
        return None
    try:
        return _fernet().decrypt(token.encode()).decode()
    except (InvalidToken, ValueError):
        return None
