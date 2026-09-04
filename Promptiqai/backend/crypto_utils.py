"""
Symmetric encryption helpers for secrets stored at rest (Databricks tokens,
S3 keys, SSO client secrets) in the Postgres settings/sso_configurations tables.

Requires ENCRYPTION_KEY (a Fernet key) in the environment. Generate one with:
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
"""

import os
from cryptography.fernet import Fernet, InvalidToken

_fernet = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = os.getenv('ENCRYPTION_KEY')
        if not key:
            raise RuntimeError(
                'ENCRYPTION_KEY is not set. Generate one with '
                '`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` '
                'and add it to .env.'
            )
        _fernet = Fernet(key.encode() if isinstance(key, str) else key)
    return _fernet


def encrypt_value(plaintext: str) -> str:
    """Encrypt a string for storage. Empty/None values pass through unchanged."""
    if not plaintext:
        return plaintext
    return _get_fernet().encrypt(plaintext.encode()).decode()


def decrypt_value(value: str) -> str:
    """
    Decrypt a value previously encrypted with encrypt_value.
    Falls back to returning the raw value unchanged if it isn't a valid Fernet
    token — this keeps existing plaintext values (saved before encryption was
    added) readable until they're next re-saved, rather than crashing.
    """
    if not value:
        return value
    try:
        return _get_fernet().decrypt(value.encode()).decode()
    except (InvalidToken, ValueError, UnicodeDecodeError):
        return value
