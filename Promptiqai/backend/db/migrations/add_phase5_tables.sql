-- ============================================================
-- Phase 5: Enterprise Scale — Database Migration
-- Tables: tenants, tenant_memberships, sso_configurations,
--         user_groups, user_group_memberships, system_metrics, alerts
-- ============================================================

-- Tenants (multi-tenant isolation)
CREATE TABLE IF NOT EXISTS tenants (
    id              TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    name            TEXT NOT NULL,
    slug            TEXT UNIQUE NOT NULL,
    domain          TEXT,
    logo_url        TEXT,
    primary_color   TEXT DEFAULT '#6366f1',
    plan            TEXT DEFAULT 'free' CHECK (plan IN ('free', 'pro', 'enterprise')),
    max_users       INTEGER DEFAULT 10,
    max_documents   INTEGER DEFAULT 1000,
    max_queries_per_day INTEGER DEFAULT 500,
    is_active       BOOLEAN DEFAULT true,
    settings        JSONB DEFAULT '{}',
    created_at      TIMESTAMP DEFAULT NOW(),
    updated_at      TIMESTAMP DEFAULT NOW()
);

-- Tenant memberships (user ↔ tenant relationship)
CREATE TABLE IF NOT EXISTS tenant_memberships (
    id          SERIAL PRIMARY KEY,
    tenant_id   TEXT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role        TEXT DEFAULT 'member' CHECK (role IN ('owner', 'admin', 'member', 'viewer')),
    invited_by  INTEGER,
    joined_at   TIMESTAMP DEFAULT NOW(),
    UNIQUE(tenant_id, user_id)
);

-- SSO configurations (per-tenant SSO provider setup)
CREATE TABLE IF NOT EXISTS sso_configurations (
    id                  SERIAL PRIMARY KEY,
    tenant_id           TEXT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    provider            TEXT NOT NULL CHECK (provider IN ('azure_ad', 'okta', 'google', 'keycloak', 'custom')),
    client_id           TEXT NOT NULL,
    client_secret_enc   TEXT NOT NULL,
    metadata_url        TEXT,
    authorization_url   TEXT,
    token_url           TEXT,
    userinfo_url        TEXT,
    scopes              TEXT DEFAULT 'openid email profile',
    attribute_mapping   JSONB DEFAULT '{"email": "email", "name": "name", "role": "role"}',
    is_active           BOOLEAN DEFAULT true,
    created_at          TIMESTAMP DEFAULT NOW(),
    updated_at          TIMESTAMP DEFAULT NOW(),
    UNIQUE(tenant_id, provider)
);

-- User groups (permission-based grouping)
CREATE TABLE IF NOT EXISTS user_groups (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    description TEXT,
    tenant_id   TEXT REFERENCES tenants(id) ON DELETE CASCADE,
    permissions JSONB DEFAULT '{}',
    created_at  TIMESTAMP DEFAULT NOW(),
    updated_at  TIMESTAMP DEFAULT NOW()
);

-- User-group memberships
CREATE TABLE IF NOT EXISTS user_group_memberships (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    group_id    INTEGER NOT NULL REFERENCES user_groups(id) ON DELETE CASCADE,
    added_at    TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, group_id)
);

-- System metrics (operations monitoring)
CREATE TABLE IF NOT EXISTS system_metrics (
    id              SERIAL PRIMARY KEY,
    metric_name     TEXT NOT NULL,
    metric_value    REAL NOT NULL,
    unit            TEXT DEFAULT '',
    component       TEXT NOT NULL CHECK (component IN ('elasticsearch', 'ollama', 'postgres', 'backend', 'system')),
    timestamp       TIMESTAMP DEFAULT NOW()
);

-- Alerts (operational alerts)
CREATE TABLE IF NOT EXISTS alerts (
    id              SERIAL PRIMARY KEY,
    severity        TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
    message         TEXT NOT NULL,
    component       TEXT NOT NULL,
    details         JSONB DEFAULT '{}',
    triggered_at    TIMESTAMP DEFAULT NOW(),
    acknowledged_by INTEGER REFERENCES users(id),
    acknowledged_at TIMESTAMP,
    resolved_at     TIMESTAMP,
    is_active       BOOLEAN DEFAULT true
);

-- Add tenant_id to existing tables (backward compatible — nullable)
ALTER TABLE agents ADD COLUMN IF NOT EXISTS tenant_id TEXT REFERENCES tenants(id);
ALTER TABLE workflows ADD COLUMN IF NOT EXISTS tenant_id TEXT REFERENCES tenants(id);
ALTER TABLE workflow_executions ADD COLUMN IF NOT EXISTS tenant_id TEXT REFERENCES tenants(id);

-- Add extra user fields for identity management
ALTER TABLE users ADD COLUMN IF NOT EXISTS department TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'suspended'));
ALTER TABLE users ADD COLUMN IF NOT EXISTS full_name TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS tenant_id TEXT REFERENCES tenants(id);
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login TIMESTAMP;
ALTER TABLE users ADD COLUMN IF NOT EXISTS login_count INTEGER DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT NOW();

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_tenants_slug ON tenants(slug);
CREATE INDEX IF NOT EXISTS idx_tenant_memberships_user ON tenant_memberships(user_id);
CREATE INDEX IF NOT EXISTS idx_tenant_memberships_tenant ON tenant_memberships(tenant_id);
CREATE INDEX IF NOT EXISTS idx_sso_config_tenant ON sso_configurations(tenant_id);
CREATE INDEX IF NOT EXISTS idx_user_groups_tenant ON user_groups(tenant_id);
CREATE INDEX IF NOT EXISTS idx_system_metrics_time ON system_metrics(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_system_metrics_component ON system_metrics(component, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_active ON alerts(is_active, triggered_at DESC);
CREATE INDEX IF NOT EXISTS idx_users_tenant ON users(tenant_id);
CREATE INDEX IF NOT EXISTS idx_users_status ON users(status);
