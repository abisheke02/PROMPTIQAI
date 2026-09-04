"""
Unit tests for crypto_utils — no database or network needed.
"""

from crypto_utils import encrypt_value, decrypt_value


def test_round_trip():
    secret = "dapi-some-real-token-abc123"
    encrypted = encrypt_value(secret)
    assert encrypted != secret
    assert decrypt_value(encrypted) == secret


def test_empty_and_none_pass_through_unchanged():
    assert encrypt_value("") == ""
    assert encrypt_value(None) is None
    assert decrypt_value("") == ""
    assert decrypt_value(None) is None


def test_legacy_plaintext_falls_back_instead_of_raising():
    """
    Values saved before encryption was added are plain strings, not Fernet
    tokens. decrypt_value must return them unchanged rather than crash, so
    existing settings stay readable until the next time they're re-saved.
    """
    assert decrypt_value("a-plain-token-saved-before-encryption") == (
        "a-plain-token-saved-before-encryption"
    )


def test_encrypted_values_are_not_human_readable():
    encrypted = encrypt_value("super-secret-value")
    assert "super-secret-value" not in encrypted
