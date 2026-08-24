-- EnterpriseIQ — Postgres schema
-- Runs automatically on first container start via docker-entrypoint-initdb.d

CREATE TABLE IF NOT EXISTS users (
    id         SERIAL PRIMARY KEY,
    email      TEXT UNIQUE NOT NULL,
    role       TEXT NOT NULL,  -- 'admin', 'manager', 'analyst', 'viewer'
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS documents (
    id          SERIAL PRIMARY KEY,
    source_id   TEXT UNIQUE NOT NULL,  -- Databricks doc ID
    department  TEXT,
    doc_type    TEXT,
    indexed_at  TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_log (
    id                 SERIAL PRIMARY KEY,
    user_id            INTEGER REFERENCES users(id),
    query              TEXT NOT NULL,
    retrieved_doc_ids  TEXT[],
    timestamp          TIMESTAMP DEFAULT NOW()
);

-- Seed demo users
INSERT INTO users (email, role) VALUES
    ('analyst@demo.com',  'analyst'),
    ('manager@demo.com',  'manager'),
    ('admin@demo.com',    'admin')
ON CONFLICT (email) DO NOTHING;
