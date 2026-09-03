"""
Identity Management Database Models.
Enhanced user lifecycle: create, deactivate, reactivate, groups, bulk import, activity tracking.
"""

import os, json, csv, io
from datetime import datetime
from sqlalchemy import create_engine, text
import bcrypt

DB_URL = os.getenv('DB_URL', 'postgresql://admin:admin@localhost:5436/promptiq')
_engine = create_engine(DB_URL)


# ── User Lifecycle ───────────────────────────────────────────────────────────

def create_user_full(email: str, name: str = '', role: str = 'analyst',
                     tenant_id: int = None, department: str = '',
                     password: str = None) -> dict:
    """Create a user with full profile. Generates random password if not provided."""
    import secrets
    if not password:
        password = secrets.token_urlsafe(12)
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    with _engine.connect() as conn:
        # Check if user already exists
        existing = conn.execute(text("SELECT id FROM users WHERE email = :email"), {'email': email})
        if existing.fetchone():
            return {'error': f'User {email} already exists'}

        result = conn.execute(text("""
            INSERT INTO users (email, password_hash, role, department, display_name, tenant_id, status)
            VALUES (:email, :pw, :role, :dept, :name, :tenant_id, 'active')
            RETURNING id, email, role, department, display_name, status
        """), {
            'email': email, 'pw': pw_hash, 'role': role,
            'dept': department, 'name': name, 'tenant_id': tenant_id,
        })
        conn.commit()
        row = result.mappings().fetchone()
        return dict(row) if row else None


def deactivate_user(user_id: int) -> bool:
    """Soft-deactivate a user (preserves data, blocks login)."""
    with _engine.connect() as conn:
        conn.execute(text("""
            UPDATE users SET status = 'inactive', deactivated_at = NOW()
            WHERE id = :uid
        """), {'uid': user_id})
        conn.commit()
    return True


def reactivate_user(user_id: int) -> bool:
    """Reactivate a previously deactivated user."""
    with _engine.connect() as conn:
        conn.execute(text("""
            UPDATE users SET status = 'active', deactivated_at = NULL
            WHERE id = :uid
        """), {'uid': user_id})
        conn.commit()
    return True


def update_user_profile(user_id: int, **kwargs) -> dict:
    """Update user profile fields."""
    allowed = {'display_name', 'department', 'role', 'email'}
    updates = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if not updates:
        return get_user_by_id(user_id)

    set_clause = ', '.join(f"{k} = :{k}" for k in updates)
    updates['uid'] = user_id

    with _engine.connect() as conn:
        conn.execute(text(f"UPDATE users SET {set_clause} WHERE id = :uid"), updates)
        conn.commit()
    return get_user_by_id(user_id)


def get_user_by_id(user_id: int) -> dict:
    """Get user by ID."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            SELECT id, email, role, department, display_name, status,
                   created_at, deactivated_at, tenant_id
            FROM users WHERE id = :uid
        """), {'uid': user_id})
        row = result.mappings().fetchone()
        return dict(row) if row else None


def get_user_activity(user_id: int) -> dict:
    """Get user activity summary — login history, query count, last active."""
    with _engine.connect() as conn:
        # Total queries
        total_queries = conn.execute(text(
            "SELECT COUNT(*) FROM audit_queries WHERE user_id = :uid"
        ), {'uid': user_id}).scalar() or 0

        # Queries this week
        queries_this_week = conn.execute(text("""
            SELECT COUNT(*) FROM audit_queries
            WHERE user_id = :uid AND timestamp > NOW() - INTERVAL '7 days'
        """), {'uid': user_id}).scalar() or 0

        # Last query timestamp
        last_query = conn.execute(text("""
            SELECT MAX(timestamp) FROM audit_queries WHERE user_id = :uid
        """), {'uid': user_id}).scalar()

        # Recent queries
        recent = conn.execute(text("""
            SELECT question, timestamp FROM audit_queries
            WHERE user_id = :uid ORDER BY timestamp DESC LIMIT 5
        """), {'uid': user_id})
        recent_queries = [dict(r) for r in recent.mappings().fetchall()]

        return {
            'total_queries': total_queries,
            'queries_this_week': queries_this_week,
            'last_active': last_query.isoformat() if last_query else None,
            'recent_queries': recent_queries,
        }


def bulk_import_users(csv_content: str, tenant_id: int = None, default_role: str = 'analyst') -> dict:
    """
    Import users from CSV content.
    Expected columns: email, name, role, department
    Returns summary of imported/skipped/failed.
    """
    reader = csv.DictReader(io.StringIO(csv_content))
    imported = 0
    skipped = 0
    errors = []

    for row in reader:
        email = row.get('email', '').strip()
        if not email:
            continue
        name = row.get('name', '').strip() or email.split('@')[0]
        role = row.get('role', '').strip() or default_role
        department = row.get('department', '').strip()

        if role not in ('analyst', 'manager', 'admin'):
            role = default_role

        result = create_user_full(
            email=email, name=name, role=role,
            department=department, tenant_id=tenant_id,
        )
        if result and 'error' not in result:
            imported += 1
        elif result and 'error' in result:
            skipped += 1
        else:
            errors.append(email)

    return {
        'imported': imported,
        'skipped': skipped,
        'errors': errors,
        'total_processed': imported + skipped + len(errors),
    }


def list_users_paginated(tenant_id: int = None, page: int = 1, per_page: int = 20,
                         role: str = None, department: str = None,
                         status: str = None, search: str = None) -> dict:
    """Paginated user list with optional filters."""
    conditions = []
    params = {}

    if tenant_id:
        conditions.append("tenant_id = :tid")
        params['tid'] = tenant_id
    if role:
        conditions.append("role = :role")
        params['role'] = role
    if department:
        conditions.append("department = :dept")
        params['dept'] = department
    if status:
        conditions.append("status = :status")
        params['status'] = status
    if search:
        conditions.append("(email ILIKE :search OR display_name ILIKE :search)")
        params['search'] = f'%{search}%'

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    offset = (page - 1) * per_page
    params['limit'] = per_page
    params['offset'] = offset

    with _engine.connect() as conn:
        # Count total
        count_result = conn.execute(text(
            f"SELECT COUNT(*) FROM users {where_clause}"
        ), params)
        total = count_result.scalar() or 0

        # Fetch page
        result = conn.execute(text(f"""
            SELECT id, email, role, department, display_name, status,
                   created_at, tenant_id
            FROM users {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), params)
        users = [dict(row) for row in result.mappings().fetchall()]

    return {
        'users': users,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page,
    }


# ── User Groups ──────────────────────────────────────────────────────────────

def create_group(name: str, tenant_id: int = None, permissions: dict = None) -> dict:
    """Create a user group with permissions."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            INSERT INTO user_groups (name, tenant_id, permissions)
            VALUES (:name, :tid, :perms)
            RETURNING id, name, tenant_id, permissions, created_at
        """), {
            'name': name, 'tid': tenant_id,
            'perms': json.dumps(permissions or {'chat': True, 'upload': False, 'history': True}),
        })
        conn.commit()
        row = result.mappings().fetchone()
        if row:
            d = dict(row)
            d['permissions'] = json.loads(d['permissions']) if d['permissions'] else {}
            return d
        return None


def list_groups(tenant_id: int = None) -> list:
    """List all groups, optionally filtered by tenant."""
    with _engine.connect() as conn:
        if tenant_id:
            result = conn.execute(text("""
                SELECT g.id, g.name, g.permissions, g.created_at,
                       COUNT(gm.user_id) as member_count
                FROM user_groups g
                LEFT JOIN user_group_memberships gm ON gm.group_id = g.id
                WHERE g.tenant_id = :tid OR g.tenant_id IS NULL
                GROUP BY g.id ORDER BY g.name
            """), {'tid': tenant_id})
        else:
            result = conn.execute(text("""
                SELECT g.id, g.name, g.permissions, g.created_at,
                       COUNT(gm.user_id) as member_count
                FROM user_groups g
                LEFT JOIN user_group_memberships gm ON gm.group_id = g.id
                GROUP BY g.id ORDER BY g.name
            """))
        groups = []
        for row in result.mappings().fetchall():
            d = dict(row)
            d['permissions'] = json.loads(d['permissions']) if d['permissions'] else {}
            groups.append(d)
        return groups


def update_group(group_id: int, name: str = None, permissions: dict = None) -> dict:
    """Update group name or permissions."""
    with _engine.connect() as conn:
        if name:
            conn.execute(text("UPDATE user_groups SET name = :name WHERE id = :gid"),
                        {'name': name, 'gid': group_id})
        if permissions:
            conn.execute(text("UPDATE user_groups SET permissions = :perms WHERE id = :gid"),
                        {'perms': json.dumps(permissions), 'gid': group_id})
        conn.commit()

    with _engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM user_groups WHERE id = :gid"), {'gid': group_id})
        row = result.mappings().fetchone()
        if row:
            d = dict(row)
            d['permissions'] = json.loads(d['permissions']) if d['permissions'] else {}
            return d
        return None


def add_to_group(group_id: int, user_id: int) -> bool:
    """Add a user to a group."""
    with _engine.connect() as conn:
        try:
            conn.execute(text("""
                INSERT INTO user_group_memberships (group_id, user_id)
                VALUES (:gid, :uid) ON CONFLICT DO NOTHING
            """), {'gid': group_id, 'uid': user_id})
            conn.commit()
            return True
        except Exception:
            return False


def remove_from_group(group_id: int, user_id: int) -> bool:
    """Remove a user from a group."""
    with _engine.connect() as conn:
        conn.execute(text("""
            DELETE FROM user_group_memberships WHERE group_id = :gid AND user_id = :uid
        """), {'gid': group_id, 'uid': user_id})
        conn.commit()
    return True


def get_group_members(group_id: int) -> list:
    """Get all members of a group."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            SELECT u.id, u.email, u.role, u.display_name, u.department
            FROM user_group_memberships gm
            JOIN users u ON u.id = gm.user_id
            WHERE gm.group_id = :gid
            ORDER BY u.email
        """), {'gid': group_id})
        return [dict(row) for row in result.mappings().fetchall()]
