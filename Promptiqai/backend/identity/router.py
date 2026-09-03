"""
Identity Management API Router.
Full user lifecycle, groups, bulk import, and activity tracking.
All endpoints require JWT authentication with admin or manager role.
"""

import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from .schemas import UserCreate, UserUpdate, GroupCreate, GroupUpdate, GroupMemberAdd
from .models import (
    create_user_full, deactivate_user, reactivate_user, update_user_profile,
    get_user_by_id, get_user_activity, bulk_import_users, list_users_paginated,
    create_group, list_groups, update_group, add_to_group, remove_from_group,
    get_group_members,
)

router = APIRouter(prefix='/identity', tags=['Identity Management'])


# ── Auth (self-contained, same convention as other new routers) ──────────────

SECRET_KEY = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {'id': int(payload['sub']), 'email': payload['email'], 'role': payload['role']}
    except JWTError:
        raise HTTPException(status_code=401, detail='Invalid or expired token')


# ── User CRUD ────────────────────────────────────────────────────────────────

@router.get('/users')
async def api_list_users(
    page: int = 1, per_page: int = 20,
    role: str = None, department: str = None,
    status: str = None, search: str = None,
    user=Depends(get_current_user)
):
    """List users with pagination and filters. Admin/Manager only."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')
    return list_users_paginated(
        page=page, per_page=per_page,
        role=role, department=department,
        status=status, search=search,
    )


@router.post('/users')
async def api_create_user(req: UserCreate, user=Depends(get_current_user)):
    """Create a new user. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    result = create_user_full(
        email=req.email, name=req.name, role=req.role,
        department=req.department, password=req.password,
        tenant_id=req.tenant_id,
    )
    if not result:
        raise HTTPException(status_code=500, detail='Failed to create user')
    if 'error' in result:
        raise HTTPException(status_code=409, detail=result['error'])
    return result


@router.put('/users/{user_id}')
async def api_update_user(user_id: int, req: UserUpdate, user=Depends(get_current_user)):
    """Update user profile. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    target = get_user_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail='User not found')
    updated = update_user_profile(user_id, **req.dict(exclude_unset=True))
    return updated


@router.post('/users/{user_id}/deactivate')
async def api_deactivate_user(user_id: int, user=Depends(get_current_user)):
    """Deactivate a user (soft delete — preserves data, blocks login). Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    if user_id == user['id']:
        raise HTTPException(status_code=400, detail='Cannot deactivate yourself')
    target = get_user_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail='User not found')
    deactivate_user(user_id)
    return {'status': 'deactivated', 'user_id': user_id}


@router.post('/users/{user_id}/reactivate')
async def api_reactivate_user(user_id: int, user=Depends(get_current_user)):
    """Reactivate a previously deactivated user. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    target = get_user_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail='User not found')
    reactivate_user(user_id)
    return {'status': 'reactivated', 'user_id': user_id}


@router.get('/users/{user_id}/activity')
async def api_user_activity(user_id: int, user=Depends(get_current_user)):
    """Get user activity summary. Admin/Manager only."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')
    target = get_user_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail='User not found')
    activity = get_user_activity(user_id)
    return {**target, **activity}


@router.post('/users/bulk-import')
async def api_bulk_import(file: UploadFile = File(...), user=Depends(get_current_user)):
    """
    Bulk import users from CSV file.
    CSV must have columns: email, name, role, department
    Admin only.
    """
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')

    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail='Only CSV files are supported')

    content = await file.read()
    csv_text = content.decode('utf-8')

    result = bulk_import_users(csv_text)
    return result


# ── Groups ───────────────────────────────────────────────────────────────────

@router.get('/groups')
async def api_list_groups(user=Depends(get_current_user)):
    """List all user groups."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')
    return list_groups()


@router.post('/groups')
async def api_create_group(req: GroupCreate, user=Depends(get_current_user)):
    """Create a new user group. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    group = create_group(name=req.name, tenant_id=req.tenant_id, permissions=req.permissions)
    if not group:
        raise HTTPException(status_code=500, detail='Failed to create group')
    return group


@router.put('/groups/{group_id}')
async def api_update_group(group_id: int, req: GroupUpdate, user=Depends(get_current_user)):
    """Update group name or permissions. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    updated = update_group(group_id, name=req.name, permissions=req.permissions)
    if not updated:
        raise HTTPException(status_code=404, detail='Group not found')
    return updated


@router.get('/groups/{group_id}/members')
async def api_group_members(group_id: int, user=Depends(get_current_user)):
    """Get all members of a group."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')
    return get_group_members(group_id)


@router.post('/groups/{group_id}/members')
async def api_add_to_group(group_id: int, req: GroupMemberAdd, user=Depends(get_current_user)):
    """Add a user to a group. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    success = add_to_group(group_id, req.user_id)
    if not success:
        raise HTTPException(status_code=400, detail='Failed to add user to group')
    return {'status': 'added', 'group_id': group_id, 'user_id': req.user_id}


@router.delete('/groups/{group_id}/members/{user_id}')
async def api_remove_from_group(group_id: int, user_id: int, user=Depends(get_current_user)):
    """Remove a user from a group. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    remove_from_group(group_id, user_id)
    return {'status': 'removed', 'group_id': group_id, 'user_id': user_id}
