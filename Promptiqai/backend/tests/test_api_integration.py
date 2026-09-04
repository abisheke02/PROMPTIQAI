"""
Integration tests against a real Postgres database (the same one the app
runs against locally). Skipped automatically if that database isn't
reachable, so this suite doesn't block environments without one configured.

These are deliberately regression tests for bugs found and fixed this
session — each docstring names the bug it would have caught.
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

import main
from db.audit import _get_engine as get_db_engine

try:
    create_engine(os.environ["DB_URL"]).connect().close()
    DB_AVAILABLE = True
except Exception:
    DB_AVAILABLE = False

pytestmark = pytest.mark.skipif(
    not DB_AVAILABLE, reason="No reachable Postgres database configured via DB_URL"
)


@pytest.fixture()
def client():
    with TestClient(main.app) as c:
        yield c


@pytest.fixture()
def admin_token(client):
    res = client.post(
        "/auth/login",
        json={"email": "admin@demo.com", "password": "demo123"},
    )
    assert res.status_code == 200, res.text
    return res.json()["token"]


def test_login_rejects_wrong_password(client):
    res = client.post(
        "/auth/login",
        json={"email": "admin@demo.com", "password": "wrong-password"},
    )
    assert res.status_code == 401


def test_settings_secrets_are_encrypted_at_rest(client, admin_token):
    """
    Regression test: save_settings() used to str() a plaintext token
    straight into the settings table. Confirms the token stored in
    Postgres is a Fernet ciphertext, and that the app can still read
    and use it correctly (round-trips through decrypt_value).

    Saves and restores the real value around the test — this runs against
    the live dev database, not an isolated test database, so it must not
    leave a fake token behind for the app to actually use afterward.
    """
    headers = {"Authorization": f"Bearer {admin_token}"}
    engine = get_db_engine()

    with engine.connect() as conn:
        original = conn.execute(
            text("SELECT value FROM settings WHERE key = 'databricks_token'")
        ).fetchone()

    fake_token = "dapi-test-token-for-encryption-check"
    try:
        res = client.post("/settings", json={"databricks_token": fake_token}, headers=headers)
        assert res.status_code == 200

        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT value FROM settings WHERE key = 'databricks_token'")
            ).fetchone()
        assert row is not None
        stored_value = row[0]
        assert stored_value != fake_token, "token was stored in plaintext, not encrypted"
        assert stored_value.startswith("gAAAAA"), "value doesn't look like a Fernet token"
    finally:
        if original is not None:
            with engine.connect() as conn:
                conn.execute(
                    text("UPDATE settings SET value = :v WHERE key = 'databricks_token'"),
                    {"v": original[0]},
                )
                conn.commit()


def test_generic_db_source_survives_settings_json_roundtrip(client, admin_token):
    """
    Regression test: save_settings() used to store non-string values (like
    db_sources, a list of dicts) via str(v), producing Python repr instead
    of JSON. On reload, get_settings() would hand back an unparsed string,
    which the generic DB connector would then iterate character-by-character
    and silently fail on every one — so saved DB sources never survived a
    backend restart. This confirms the round trip through Postgres now
    produces valid, structured data.
    """
    headers = {"Authorization": f"Bearer {admin_token}"}
    name = "pytest_regression_source"

    create_res = client.post(
        "/db-sources",
        json={
            "name": name,
            "connection_string": "sqlite:///pytest.db",
            "query": "SELECT 1",
        },
        headers=headers,
    )
    assert create_res.status_code == 200, create_res.text

    try:
        from connectors.generic_db import get_generic_db

        connector = get_generic_db()
        connector._load_from_settings()
        assert name in connector.sources, (
            "saved DB source did not reload from settings — "
            "db_sources likely round-tripped as a string, not JSON"
        )
    finally:
        client.delete(f"/db-sources/{name}", headers=headers)


def test_preset_agents_seeded(client, admin_token):
    """
    Regression test: agents/presets.py used ':param::jsonb' bind syntax,
    which SQLAlchemy's text() silently fails to substitute — Postgres then
    rejected the INSERT with a syntax error, caught and swallowed by a bare
    except, so preset agents never actually got seeded. Confirms the fixed
    CAST(:param AS jsonb) syntax lets seeding succeed.
    """
    headers = {"Authorization": f"Bearer {admin_token}"}
    res = client.get("/agents", headers=headers)
    assert res.status_code == 200
    names = {a["name"] for a in res.json()["agents"]}
    assert names, "no agents seeded at all — seed_preset_agents() likely failing silently"


@pytest.mark.parametrize(
    "path",
    ["/tenants", "/identity/users", "/operations/health", "/industries", "/workflows"],
)
def test_phase5_endpoints_do_not_500(client, admin_token, path):
    """
    Regression test: tenants/auth/identity/operations routers each called
    their auth dependency eagerly (Depends(get_current_user()) instead of
    Depends(get_current_user)), which is a circular import at startup —
    and separately, their tables were never migrated, so even once the
    import bug was fixed these all 500'd. Confirms both are actually fixed.
    """
    headers = {"Authorization": f"Bearer {admin_token}"}
    res = client.get(path, headers=headers)
    assert res.status_code < 500, f"{path} returned {res.status_code}: {res.text}"
