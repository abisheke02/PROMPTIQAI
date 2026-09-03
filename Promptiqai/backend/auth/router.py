"""
SSO Authentication Router.
Handles OIDC login initiation, IdP callback, and SSO configuration management.
"""

import os
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from pydantic import BaseModel
from typing import Optional

from .models import save_sso_config, get_sso_config, delete_sso_config
from .sso import SSOProvider
from tenants.models import get_tenant_by_slug

router = APIRouter(prefix='/auth/sso', tags=['SSO Authentication'])

BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:8000')


# ── Schemas ──────────────────────────────────────────────────────────────────

class SSOConfigRequest(BaseModel):
    provider: str  # azure_ad, okta, google, keycloak, custom
    client_id: str
    client_secret: str
    metadata_url: str = ''
    authorization_url: str = ''
    token_url: str = ''
    userinfo_url: str = ''
    scopes: str = 'openid email profile'
    attribute_mapping: dict = {}


class SSOConfigResponse(BaseModel):
    id: Optional[int] = None
    tenant_id: int
    provider: str
    client_id: str
    metadata_url: str = ''
    authorization_url: str = ''
    token_url: str = ''
    userinfo_url: str = ''
    scopes: str = ''
    attribute_mapping: dict = {}
    is_active: bool = True


# ── Auth dependency (self-contained, same convention as other new routers) ───

SECRET_KEY = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {'id': int(payload['sub']), 'email': payload['email'], 'role': payload['role']}
    except JWTError:
        raise HTTPException(status_code=401, detail='Invalid or expired token')


# ── Login Flow ───────────────────────────────────────────────────────────────

@router.get('/{tenant_slug}/login')
async def sso_login(tenant_slug: str, request: Request):
    """
    Initiate SSO login for a tenant.
    Redirects the user to the identity provider's login page.
    """
    tenant = get_tenant_by_slug(tenant_slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')

    try:
        provider = SSOProvider(tenant['id'])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    redirect_uri = f"{BACKEND_URL}/auth/sso/{tenant_slug}/callback"
    result = provider.initiate_login(redirect_uri)
    return RedirectResponse(url=result['auth_url'])


@router.get('/{tenant_slug}/callback')
async def sso_callback(tenant_slug: str, code: str = '', state: str = '', error: str = ''):
    """
    Handle IdP callback after user authenticates.
    Exchanges code for token, creates/matches user, returns app JWT.
    """
    if error:
        raise HTTPException(status_code=400, detail=f'SSO provider error: {error}')

    if not code or not state:
        raise HTTPException(status_code=400, detail='Missing code or state parameter')

    tenant = get_tenant_by_slug(tenant_slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')

    try:
        provider = SSOProvider(tenant['id'])
        user_info = provider.handle_callback(code, state)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not user_info.get('email'):
        raise HTTPException(status_code=400, detail='Could not extract email from SSO response')

    # Find or create user
    from db.audit import verify_login, get_users
    email = user_info['email']
    name = user_info.get('name', email.split('@')[0])

    # Check if user exists
    from sqlalchemy import create_engine, text
    db_url = os.getenv('DB_URL', 'postgresql://admin:admin@localhost:5436/promptiq')
    engine = create_engine(db_url)

    with engine.connect() as conn:
        result = conn.execute(text("SELECT id, email, role FROM users WHERE email = :email"), {'email': email})
        existing_user = result.mappings().fetchone()

        if existing_user:
            user_id = existing_user['id']
            role = existing_user['role']
        else:
            # Create new user (SSO users get 'analyst' role by default)
            import bcrypt
            temp_password = bcrypt.hashpw(b'sso-managed', bcrypt.gensalt()).decode()
            conn.execute(text("""
                INSERT INTO users (email, password_hash, role)
                VALUES (:email, :pw, 'analyst')
            """), {'email': email, 'pw': temp_password})
            conn.commit()

            result = conn.execute(text("SELECT id FROM users WHERE email = :email"), {'email': email})
            new_user = result.mappings().fetchone()
            user_id = new_user['id']
            role = 'analyst'

        # Ensure user is a member of this tenant
        from tenants.models import add_member
        add_member(tenant['id'], user_id, role='member')

    # Generate app JWT
    from main import create_token
    token = create_token(user_id, email, role)

    # Redirect to frontend with token
    frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:3000')
    return RedirectResponse(url=f"{frontend_url}/sso-callback?token={token}&email={email}&role={role}")


# ── SSO Configuration (Admin) ────────────────────────────────────────────────

@router.post('/{tenant_slug}/configure')
async def configure_sso(tenant_slug: str, req: SSOConfigRequest, user=Depends(get_current_user)):
    """Configure SSO for a tenant. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')

    tenant = get_tenant_by_slug(tenant_slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')

    valid_providers = {'azure_ad', 'okta', 'google', 'keycloak', 'custom'}
    if req.provider not in valid_providers:
        raise HTTPException(status_code=400, detail=f'Invalid provider. Must be one of: {valid_providers}')

    config = save_sso_config(
        tenant_id=tenant['id'], provider=req.provider,
        client_id=req.client_id, client_secret=req.client_secret,
        metadata_url=req.metadata_url, authorization_url=req.authorization_url,
        token_url=req.token_url, userinfo_url=req.userinfo_url,
        scopes=req.scopes, attribute_mapping=req.attribute_mapping or {},
    )
    return {'status': 'configured', 'provider': req.provider, 'tenant': tenant_slug}


@router.get('/{tenant_slug}/config')
async def get_config(tenant_slug: str, user=Depends(get_current_user)):
    """Get SSO configuration for a tenant (secrets redacted)."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Insufficient permissions')

    tenant = get_tenant_by_slug(tenant_slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')

    config = get_sso_config(tenant['id'])
    if not config:
        return {'configured': False, 'tenant': tenant_slug}

    return {
        'configured': True,
        'provider': config['provider'],
        'client_id': config['client_id'],
        'metadata_url': config.get('metadata_url', ''),
        'scopes': config.get('scopes', ''),
        'attribute_mapping': config.get('attribute_mapping', {}),
        'is_active': config['is_active'],
    }


@router.delete('/{tenant_slug}/config')
async def remove_config(tenant_slug: str, user=Depends(get_current_user)):
    """Remove SSO configuration for a tenant. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')

    tenant = get_tenant_by_slug(tenant_slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')

    delete_sso_config(tenant['id'])
    return {'status': 'removed', 'tenant': tenant_slug}
