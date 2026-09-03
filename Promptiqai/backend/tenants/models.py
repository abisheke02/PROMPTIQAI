"""
Tenant Database Models & CRUD Operations.
Provides workspace isolation — each tenant has its own users, documents, and limits.
Backward-compatible: tenant_id is nullable so single-tenant mode works without config.
"""

import os, json
from datetime import datetime
from sqlalchemy import create_engine, text

DB_URL = os.getenv('DB_URL', 'postgresql://admin:admin123@localhost:5436/promptiq')
_engine = create_engine(DB_URL)


# ── Tenant CRUD ──────────────────────────────────────────────────────────────

def create_tenant(name: str, slug: str, domain: str = '', plan: str = 'free',
                  max_users: int = 10, max_documents: int = 1000,
                  max_queries_per_day: int = 500, logo_url: str = '',
                  primary_color: str = '#6366f1', settings: dict = None) -> dict:
    """Create a new tenant (organization workspace)."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            INSERT INTO tenants (name, slug, domain, logo_url, primary_color, plan,
                                 max_users, max_documents, max_queries_per_day, settings)
            VALUES (:name, :slug, :domain, :logo_url, :primary_color, :plan,
                    :max_users, :max_documents, :max_queries_per_day, :settings)
            RETURNING id, name, slug, domain, plan, is_active, created_at
        """), {
            'name': name, 'slug': slug, 'domain': domain,
            'logo_url': logo_url, 'primary_color': primary_color,
            'plan': plan, 'max_users': max_users,
            'max_documents': max_documents, 'max_queries_per_day': max_queries_per_day,
            'settings': json.dumps(settings or {}),
        })
        conn.commit()
        row = result.mappings().fetchone()
        return dict(row) if row else None


def get_tenant(tenant_id: int) -> dict:
    """Get tenant by ID."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            SELECT id, name, slug, domain, logo_url, primary_color, plan,
                   max_users, max_documents, max_queries_per_day,
                   is_active, created_at, settings
            FROM tenants WHERE id = :id
        """), {'id': tenant_id})
        row = result.mappings().fetchone()
        if row:
            d = dict(row)
            d['settings'] = json.loads(d['settings']) if d['settings'] else {}
            return d
        return None


def get_tenant_by_slug(slug: str) -> dict:
    """Get tenant by unique slug."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            SELECT id, name, slug, domain, logo_url, primary_color, plan,
                   max_users, max_documents, max_queries_per_day,
                   is_active, created_at, settings
            FROM tenants WHERE slug = :slug
        """), {'slug': slug})
        row = result.mappings().fetchone()
        if row:
            d = dict(row)
            d['settings'] = json.loads(d['settings']) if d['settings'] else {}
            return d
        return None


def update_tenant(slug: str, **kwargs) -> dict:
    """Update tenant fields by slug."""
    allowed = {'name', 'domain', 'logo_url', 'primary_color', 'plan',
               'max_users', 'max_documents', 'max_queries_per_day', 'is_active', 'settings'}
    updates = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if not updates:
        return get_tenant_by_slug(slug)

    if 'settings' in updates and isinstance(updates['settings'], dict):
        updates['settings'] = json.dumps(updates['settings'])

    set_clause = ', '.join(f"{k} = :{k}" for k in updates)
    updates['slug'] = slug

    with _engine.connect() as conn:
        conn.execute(text(f"UPDATE tenants SET {set_clause} WHERE slug = :slug"), updates)
        conn.commit()
    return get_tenant_by_slug(slug)


def list_tenants(active_only: bool = True) -> list:
    """List all tenants."""
    with _engine.connect() as conn:
        query = "SELECT id, name, slug, domain, plan, is_active, created_at FROM tenants"
        if active_only:
            query += " WHERE is_active = true"
        query += " ORDER BY created_at DESC"
        result = conn.execute(text(query))
        return [dict(row) for row in result.mappings().fetchall()]


def delete_tenant(slug: str) -> bool:
    """Soft-delete (deactivate) a tenant."""
    with _engine.connect() as conn:
        conn.execute(text("UPDATE tenants SET is_active = false WHERE slug = :slug"), {'slug': slug})
        conn.commit()
    return True


# ── Membership CRUD ──────────────────────────────────────────────────────────

def add_member(tenant_id: int, user_id: int, role: str = 'member', invited_by: int = None) -> dict:
    """Add a user to a tenant with a specific role."""
    with _engine.connect() as conn:
        # Check if already a member
        existing = conn.execute(text("""
            SELECT id FROM tenant_memberships
            WHERE tenant_id = :tid AND user_id = :uid
        """), {'tid': tenant_id, 'uid': user_id}).fetchone()
        if existing:
            # Update role
            conn.execute(text("""
                UPDATE tenant_memberships SET role = :role
                WHERE tenant_id = :tid AND user_id = :uid
            """), {'role': role, 'tid': tenant_id, 'uid': user_id})
            conn.commit()
            return {'tenant_id': tenant_id, 'user_id': user_id, 'role': role}

        result = conn.execute(text("""
            INSERT INTO tenant_memberships (tenant_id, user_id, role, invited_by)
            VALUES (:tid, :uid, :role, :invited_by)
            RETURNING id, tenant_id, user_id, role, joined_at
        """), {'tid': tenant_id, 'uid': user_id, 'role': role, 'invited_by': invited_by})
        conn.commit()
        row = result.mappings().fetchone()
        return dict(row) if row else None


def remove_member(tenant_id: int, user_id: int) -> bool:
    """Remove a user from a tenant."""
    with _engine.connect() as conn:
        conn.execute(text("""
            DELETE FROM tenant_memberships
            WHERE tenant_id = :tid AND user_id = :uid
        """), {'tid': tenant_id, 'uid': user_id})
        conn.commit()
    return True


def get_tenant_members(tenant_id: int) -> list:
    """Get all members of a tenant with user details."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            SELECT tm.id, tm.user_id, tm.role, tm.joined_at,
                   u.email, u.role as user_role
            FROM tenant_memberships tm
            JOIN users u ON u.id = tm.user_id
            WHERE tm.tenant_id = :tid
            ORDER BY tm.joined_at ASC
        """), {'tid': tenant_id})
        return [dict(row) for row in result.mappings().fetchall()]


def get_user_tenants(user_id: int) -> list:
    """Get all tenants a user belongs to."""
    with _engine.connect() as conn:
        result = conn.execute(text("""
            SELECT t.id, t.name, t.slug, t.domain, t.plan, tm.role as membership_role
            FROM tenant_memberships tm
            JOIN tenants t ON t.id = tm.tenant_id
            WHERE tm.user_id = :uid AND t.is_active = true
            ORDER BY t.name ASC
        """), {'uid': user_id})
        return [dict(row) for row in result.mappings().fetchall()]


def get_tenant_usage(tenant_id: int) -> dict:
    """Get current usage stats for a tenant."""
    with _engine.connect() as conn:
        members = conn.execute(text(
            "SELECT COUNT(*) as cnt FROM tenant_memberships WHERE tenant_id = :tid"
        ), {'tid': tenant_id}).scalar() or 0

        # Get tenant limits
        tenant = get_tenant(tenant_id)
        if not tenant:
            return {}

        # Count queries today (if audit_queries has tenant_id)
        queries_today = conn.execute(text("""
            SELECT COUNT(*) FROM audit_queries
            WHERE DATE(timestamp) = CURRENT_DATE
            AND (tenant_id = :tid OR tenant_id IS NULL)
        """), {'tid': tenant_id}).scalar() or 0

        return {
            'current_users': members,
            'max_users': tenant['max_users'],
            'current_documents': 0,  # placeholder until doc tracking per tenant
            'max_documents': tenant['max_documents'],
            'queries_today': queries_today,
            'max_queries_per_day': tenant['max_queries_per_day'],
            'plan': tenant['plan'],
        }
