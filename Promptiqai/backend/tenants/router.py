"""
Tenant Management API Router.
Provides CRUD for tenants (org workspaces) and membership management.
All endpoints require JWT authentication.
"""

import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from .schemas import TenantCreate, TenantUpdate, TenantMemberCreate
from .models import (
    create_tenant, get_tenant, get_tenant_by_slug, update_tenant,
    list_tenants, delete_tenant, add_member, remove_member,
    get_tenant_members, get_user_tenants, get_tenant_usage,
)

router = APIRouter(prefix='/tenants', tags=['Tenants'])


# ── Auth (self-contained, same convention as agents/workflows/industries routers) ──

SECRET_KEY = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {'id': int(payload['sub']), 'email': payload['email'], 'role': payload['role']}
    except JWTError:
        raise HTTPException(status_code=401, detail='Invalid or expired token')


# ── Tenant CRUD ──────────────────────────────────────────────────────────────

@router.post('')
async def api_create_tenant(req: TenantCreate, user=Depends(get_current_user)):
    """Create a new tenant. Requires admin role."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required to create tenants')
    existing = get_tenant_by_slug(req.slug)
    if existing:
        raise HTTPException(status_code=409, detail=f'Tenant slug "{req.slug}" already exists')
    tenant = create_tenant(
        name=req.name, slug=req.slug, domain=req.domain,
        plan=req.plan, max_users=req.max_users,
        max_documents=req.max_documents, max_queries_per_day=req.max_queries_per_day,
        logo_url=req.logo_url, primary_color=req.primary_color,
        settings=req.settings,
    )
    if not tenant:
        raise HTTPException(status_code=500, detail='Failed to create tenant')
    # Auto-add creator as owner
    add_member(tenant['id'], user['id'], role='owner')
    return tenant


@router.get('')
async def api_list_tenants(user=Depends(get_current_user)):
    """List tenants. Admin sees all; others see only their memberships."""
    if user['role'] == 'admin':
        return list_tenants(active_only=False)
    return get_user_tenants(user['id'])


@router.get('/{slug}')
async def api_get_tenant(slug: str, user=Depends(get_current_user)):
    """Get tenant details by slug."""
    tenant = get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')
    return tenant


@router.put('/{slug}')
async def api_update_tenant(slug: str, req: TenantUpdate, user=Depends(get_current_user)):
    """Update tenant settings. Requires admin or tenant owner role."""
    tenant = get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')
    if user['role'] != 'admin':
        members = get_tenant_members(tenant['id'])
        user_membership = next((m for m in members if m['user_id'] == user['id']), None)
        if not user_membership or user_membership['role'] not in ('owner', 'admin'):
            raise HTTPException(status_code=403, detail='Insufficient permissions')
    updated = update_tenant(slug, **req.dict(exclude_unset=True))
    return updated


@router.delete('/{slug}')
async def api_delete_tenant(slug: str, user=Depends(get_current_user)):
    """Deactivate a tenant. Requires admin role."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    tenant = get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')
    delete_tenant(slug)
    return {'status': 'deactivated', 'slug': slug}


# ── Membership ───────────────────────────────────────────────────────────────

@router.post('/{slug}/members')
async def api_add_member(slug: str, req: TenantMemberCreate, user=Depends(get_current_user)):
    """Add a user to a tenant."""
    tenant = get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')
    if user['role'] != 'admin':
        members = get_tenant_members(tenant['id'])
        user_membership = next((m for m in members if m['user_id'] == user['id']), None)
        if not user_membership or user_membership['role'] not in ('owner', 'admin'):
            raise HTTPException(status_code=403, detail='Insufficient permissions')
    result = add_member(tenant['id'], req.user_id, role=req.role, invited_by=user['id'])
    return result


@router.delete('/{slug}/members/{user_id}')
async def api_remove_member(slug: str, user_id: int, user=Depends(get_current_user)):
    """Remove a user from a tenant."""
    tenant = get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')
    if user['role'] != 'admin':
        members = get_tenant_members(tenant['id'])
        user_membership = next((m for m in members if m['user_id'] == user['id']), None)
        if not user_membership or user_membership['role'] not in ('owner', 'admin'):
            raise HTTPException(status_code=403, detail='Insufficient permissions')
    remove_member(tenant['id'], user_id)
    return {'status': 'removed', 'user_id': user_id}


@router.get('/{slug}/members')
async def api_get_members(slug: str, user=Depends(get_current_user)):
    """Get all members of a tenant."""
    tenant = get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')
    return get_tenant_members(tenant['id'])


# ── Usage ────────────────────────────────────────────────────────────────────

@router.get('/{slug}/usage')
async def api_get_usage(slug: str, user=Depends(get_current_user)):
    """Get current usage statistics for a tenant."""
    tenant = get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail='Tenant not found')
    return get_tenant_usage(tenant['id'])
