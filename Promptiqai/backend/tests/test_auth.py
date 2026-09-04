"""
JWT creation/validation logic — exercised directly, without going through
FastAPI's dependency injection or touching the database.
"""

import asyncio

import pytest
from fastapi import HTTPException
from jose import jwt

import main


def test_create_token_round_trips_through_get_current_user():
    token = main.create_token(user_id=42, email="analyst@demo.com", role="analyst")
    user = asyncio.run(main.get_current_user(token=token))
    assert user == {"id": 42, "email": "analyst@demo.com", "role": "analyst"}


def test_get_current_user_rejects_garbage_token():
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(main.get_current_user(token="not-a-real-jwt"))
    assert exc_info.value.status_code == 401


def test_get_current_user_rejects_token_signed_with_wrong_secret():
    forged = jwt.encode(
        {"sub": "1", "email": "attacker@evil.com", "role": "admin"},
        "wrong-secret",
        algorithm=main.ALGORITHM,
    )
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(main.get_current_user(token=forged))
    assert exc_info.value.status_code == 401


def test_require_admin_rejects_non_admin_roles():
    with pytest.raises(HTTPException) as exc_info:
        main.require_admin(user={"id": 1, "email": "a@b.com", "role": "analyst"})
    assert exc_info.value.status_code == 403


def test_require_admin_allows_admin():
    user = {"id": 1, "email": "a@b.com", "role": "admin"}
    assert main.require_admin(user=user) == user
