"""
SSO Configuration Database Models.
Stores OIDC/SAML settings per tenant for enterprise identity provider integration.
"""

import os, json, sys
from datetime import datetime
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto_utils import encrypt_value, decrypt_value

DB_URL = os.getenv('DB_URL', 'postgresql://admin:demo123@localhost:5432/promptiq')
_engine = create_engine(DB_URL)


def save_sso_config(tenant_id: int, provider: str, client_id: str,
                    client_secret: str, metadata_url: str = '',
                    authorization_url: str = '', token_url: str = '',
                    userinfo_url: str = '', scopes: str = 'openid email profile',
                    attribute_mapping: dict = None) -> dict:
    """Save or update SSO configuration for a tenant."""
    # Check if config exists
    existing = get_sso_config(tenant_id)
    client_secret = encrypt_value(client_secret)

    with _engine.connect() as conn:
        if existing:
            conn.execute(text("""
                UPDATE sso_configurations SET
                    provider = :provider, client_id = :client_id,
                    client_secret = :client_secret, metadata_url = :metadata_url,
                    authorization_url = :authorization_url, token_url = :token_url,
                    userinfo_url = :userinfo_url, scopes = :scopes,
                    attribute_mapping = :attribute_mapping, is_active = true
                WHERE tenant_id = :tenant_id
            """), {
                'tenant_id': tenant_id, 'provider': provider,
                'client_id': client_id, 'client_secret': client_secret,
                'metadata_url': metadata_url, 'authorization_url': authorization_url,
                'token_url': token_url, 'userinfo_url': userinfo_url,
                'scopes': scopes,
                'attribute_mapping': json.dumps(attribute_mapping or _default_mapping(provider)),
            })
        else:
            conn.execute(text("""
                INSERT INTO sso_configurations
                    (tenant_id, provider, client_id, client_secret, metadata_url,
                     authorization_url, token_url, userinfo_url, scopes, attribute_mapping)
                VALUES (:tenant_id, :provider, :client_id, :client_secret, :metadata_url,
                        :authorization_url, :token_url, :userinfo_url, :scopes, :attribute_mapping)
            """), {
                'tenant_id': tenant_id, 'provider': provider,
                'client_id': client_id, 'client_secret': client_secret,
                'metadata_url': metadata_url, 'authorization_url': authorization_url,
                'token_url': token_url, 'userinfo_url': userinfo_url,
                'scopes': scopes,
                'attribute_mapping': json.dumps(attribute_mapping or _default_mapping(provider)),
            })
        conn.commit()
    return get_sso_config(tenant_id)


def get_sso_config(tenant_id: int) -> dict:
    """Get SSO configuration for a tenant."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            SELECT id, tenant_id, provider, client_id, metadata_url,
                   authorization_url, token_url, userinfo_url, scopes,
                   attribute_mapping, is_active, created_at
            FROM sso_configurations WHERE tenant_id = :tid AND is_active = true
        """), {'tid': tenant_id})
        row = result.mappings().fetchone()
        if row:
            d = dict(row)
            d['attribute_mapping'] = json.loads(d['attribute_mapping']) if d['attribute_mapping'] else {}
            return d
        return None


def get_sso_config_with_secret(tenant_id: int) -> dict:
    """Get full SSO config including secret (for internal use only)."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            SELECT * FROM sso_configurations WHERE tenant_id = :tid AND is_active = true
        """), {'tid': tenant_id})
        row = result.mappings().fetchone()
        if row:
            d = dict(row)
            d['attribute_mapping'] = json.loads(d['attribute_mapping']) if d['attribute_mapping'] else {}
            if d.get('client_secret'):
                d['client_secret'] = decrypt_value(d['client_secret'])
            return d
        return None


def delete_sso_config(tenant_id: int) -> bool:
    """Deactivate SSO configuration for a tenant."""
    with _engine.connect() as conn:
        conn.execute(text("""
            UPDATE sso_configurations SET is_active = false WHERE tenant_id = :tid
        """), {'tid': tenant_id})
        conn.commit()
    return True


def _default_mapping(provider: str) -> dict:
    """Default attribute mapping for common providers."""
    mappings = {
        'azure_ad': {'email': 'preferred_username', 'name': 'name', 'role': 'roles'},
        'okta': {'email': 'email', 'name': 'name', 'role': 'groups'},
        'google': {'email': 'email', 'name': 'name', 'role': 'hd'},
        'keycloak': {'email': 'email', 'name': 'preferred_username', 'role': 'realm_access.roles'},
        'custom': {'email': 'email', 'name': 'name', 'role': 'role'},
    }
    return mappings.get(provider, mappings['custom'])
