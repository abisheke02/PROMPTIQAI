-- Phase 3 Migration: Agents & Workflows tables
-- Run this if tables weren't auto-created on startup

-- ── Agents table ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS agents (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL DEFAULT 'custom',
    description TEXT DEFAULT '',
    system_prompt TEXT DEFAULT '',
    tools_config JSONB DEFAULT '[]'::jsonb,
    model_config JSONB DEFAULT '{}'::jsonb,
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE,
    run_count INTEGER DEFAULT 0,
    last_run_at TIMESTAMP,
    last_run_status TEXT DEFAULT 'never'
);

-- ── Workflows table ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS workflows (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    agent_id INTEGER REFERENCES agents(id) ON DELETE SET NULL,
    schedule_cron TEXT DEFAULT '',
    tools JSONB DEFAULT '[]'::jsonb,
    trigger_type TEXT DEFAULT 'manual',
    trigger_config JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT TRUE,
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ── Workflow Executions table ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS workflow_executions (
    id SERIAL PRIMARY KEY,
    workflow_id INTEGER NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'running',
    started_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    result_summary TEXT DEFAULT '',
    error_message TEXT DEFAULT '',
    tokens_used INTEGER DEFAULT 0,
    duration_ms INTEGER DEFAULT 0,
    triggered_by TEXT DEFAULT 'manual',
    tools_used JSONB DEFAULT '[]'::jsonb
);

-- ── Indexes ──────────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_wf_exec_workflow ON workflow_executions(workflow_id);
CREATE INDEX IF NOT EXISTS idx_wf_exec_status ON workflow_executions(status);
CREATE INDEX IF NOT EXISTS idx_agents_type ON agents(type);
CREATE INDEX IF NOT EXISTS idx_workflows_active ON workflows(is_active);
