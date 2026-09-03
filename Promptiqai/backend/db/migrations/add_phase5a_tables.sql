-- ══════════════════════════════════════════════════════════════════════════════
-- Phase 5A Migration: Multi-Tenant, SSO, Identity Management
-- Run: psql -U admin -d promptiq -f backend/db/migrations/add_phase5a_tables.sql
-- ══════════════════════════════════════════════════════════════════════════════

-- ── Tenants ─────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tenants (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    slug            VARCHAR(50) UNIQUE NOT NULL,
    domain          VARCHAR(200) DEFAULT '',
    logo_url        VARCHAR(500) DEFAULT '',
    primary_color   VARCHAR(20) DEFAULT '#6366f1',
    plan            VARCHAR(20) DEFAULT 'free' CHECK (plan IN ('free', 'pro', 'enterprise')),
    max_users       INTEGER DEFAULT 10,
    max_documents   INTEGER DEFAULT 1000,
    max_queries_per_day INTEGER DEFAULT 500,
    is_active       BOOLEAN DEFAULT true,
    created_at      TIMESTAMP DEFAULT NOW(),
    settings        JSONB DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_tenants_slug ON tenants(slug);
CREATE INDEX IF NOT EXISTS idx_tenants_active ON tenants(is_active);

-- ── Tenant Memberships ──────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tenant_memberships (
    id          SERIAL PRIMARY KEY,
    tenant_id   INTEGER REFERENCES tenants(id) ON DELETE CASCADE,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    role        VARCHAR(20) DEFAULT 'member' CHECK (role IN ('owner', 'admin', 'member', 'viewer')),
    invited_by  INTEGER REFERENCES users(id),
    joined_at   TIMESTAMP DEFAULT NOW(),
    UNIQUE(tenant_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_tm_tenant ON tenant_memberships(tenant_id);
CREATE INDEX IF NOT EXISTS idx_tm_user ON tenant_memberships(user_id);

-- ── SSO Configurations ──────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sso_configurations (
    id                  SERIAL PRIMARY KEY,
    tenant_id           INTEGER REFERENCES tenants(id) ON DELETE CASCADE,
    provider            VARCHAR(30) NOT NULL CHECK (provider IN ('azure_ad', 'okta', 'google', 'keycloak', 'custom')),
    client_id           VARCHAR(200) NOT NULL,
    client_secret       VARCHAR(500) NOT NULL,
    metadata_url        VARCHAR(500) DEFAULT '',
    authorization_url   VARCHAR(500) DEFAULT '',
    token_url           VARCHAR(500) DEFAULT '',
    userinfo_url        VARCHAR(500) DEFAULT '',
    scopes              VARCHAR(200) DEFAULT 'openid email profile',
    attribute_mapping   JSONB DEFAULT '{}',
    is_active           BOOLEAN DEFAULT true,
    created_at          TIMESTAMP DEFAULT NOW(),
    UNIQUE(tenant_id)
);

CREATE INDEX IF NOT EXISTS idx_sso_tenant ON sso_configurations(tenant_id);

-- ── User Groups ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_groups (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    tenant_id   INTEGER REFERENCES tenants(id) ON DELETE SET NULL,
    permissions JSONB DEFAULT '{"chat": true, "upload": false, "history": true}',
    created_at  TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_groups_tenant ON user_groups(tenant_id);

-- ── User Group Memberships ──────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_group_memberships (
    id          SERIAL PRIMARY KEY,
    group_id    INTEGER REFERENCES user_groups(id) ON DELETE CASCADE,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    joined_at   TIMESTAMP DEFAULT NOW(),
    UNIQUE(group_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_ugm_group ON user_group_memberships(group_id);
CREATE INDEX IF NOT EXISTS idx_ugm_user ON user_group_memberships(user_id);

-- ── Extend existing users table ─────────────────────────────────────────────
-- Add columns if they don't exist (backward compatible)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='tenant_id') THEN
        ALTER TABLE users ADD COLUMN tenant_id INTEGER REFERENCES tenants(id) ON DELETE SET NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='display_name') THEN
        ALTER TABLE users ADD COLUMN display_name VARCHAR(200) DEFAULT '';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='department') THEN
        ALTER TABLE users ADD COLUMN department VARCHAR(100) DEFAULT '';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='status') THEN
        ALTER TABLE users ADD COLUMN status VARCHAR(20) DEFAULT 'active';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='deactivated_at') THEN
        ALTER TABLE users ADD COLUMN deactivated_at TIMESTAMP;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='created_at') THEN
        ALTER TABLE users ADD COLUMN created_at TIMESTAMP DEFAULT NOW();
    END IF;
END $$;

-- ── Extend audit_log table ───────────────────────────────────────────────────
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='audit_log' AND column_name='tenant_id') THEN
        ALTER TABLE audit_log ADD COLUMN tenant_id TEXT REFERENCES tenants(id) ON DELETE SET NULL;
    END IF;
END $$;

-- ── Seed default groups ─────────────────────────────────────────────────────
INSERT INTO user_groups (name, permissions) VALUES
    ('Analysts', '{"chat": true, "upload": false, "history": true, "agents": false}'),
    ('Managers', '{"chat": true, "upload": true, "history": true, "agents": true, "workflows": true}'),
    ('Admins', '{"chat": true, "upload": true, "history": true, "agents": true, "workflows": true, "settings": true, "users": true}')
ON CONFLICT DO NOTHING;

-- ══════════════════════════════════════════════════════════════════════════════
-- Migration complete. All tables created with backward compatibility.
-- ══════════════════════════════════════════════════════════════════════════════
