"""
Agent Database Models — SQLAlchemy-based CRUD for AI agents.
Uses raw SQL via the shared engine pattern (same as db/audit.py).
"""

import os
from sqlalchemy import create_engine, text
from datetime import datetime

_engine = None

def _get_engine():
    global _engine
    if _engine is None:
        url = os.getenv('DB_URL', 'postgresql://admin:admin@localhost:5432/promptiq')
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine


def init_agents_db():
    """Create agents table if not exists."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("""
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
                )
            """))
            conn.commit()
    except Exception as e:
        print(f'[agents] init_agents_db error: {e}')


def get_all_agents(user_id: int = None) -> list:
    """Fetch all agents, optionally filtered by creator."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            if user_id:
                rows = conn.execute(text("""
                    SELECT id, name, type, description, system_prompt, tools_config,
                           model_config, created_by, created_at, updated_at, is_active,
                           run_count, last_run_at, last_run_status
                    FROM agents WHERE created_by = :uid OR type = 'preset'
                    ORDER BY created_at DESC
                """), {'uid': user_id}).fetchall()
            else:
                rows = conn.execute(text("""
                    SELECT id, name, type, description, system_prompt, tools_config,
                           model_config, created_by, created_at, updated_at, is_active,
                           run_count, last_run_at, last_run_status
                    FROM agents ORDER BY created_at DESC
                """)).fetchall()
            return [_row_to_dict(r) for r in rows]
    except Exception as e:
        print(f'[agents] get_all_agents error: {e}')
        return []


def get_agent_by_id(agent_id: int) -> dict:
    """Fetch a single agent by ID."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            row = conn.execute(text("""
                SELECT id, name, type, description, system_prompt, tools_config,
                       model_config, created_by, created_at, updated_at, is_active,
                       run_count, last_run_at, last_run_status
                FROM agents WHERE id = :id
            """), {'id': agent_id}).fetchone()
            return _row_to_dict(row) if row else None
    except Exception as e:
        print(f'[agents] get_agent_by_id error: {e}')
        return None


def create_agent(name: str, type: str, description: str, system_prompt: str,
                 tools_config: list, model_config: dict, created_by: int) -> dict:
    """Insert a new agent and return it."""
    engine = _get_engine()
    try:
        import json
        with engine.connect() as conn:
            row = conn.execute(text("""
                INSERT INTO agents (name, type, description, system_prompt, tools_config,
                                    model_config, created_by)
                VALUES (:name, :type, :desc, :prompt, CAST(:tools AS jsonb), CAST(:model AS jsonb), :uid)
                RETURNING id, name, type, description, system_prompt, tools_config,
                          model_config, created_by, created_at, updated_at, is_active,
                          run_count, last_run_at, last_run_status
            """), {
                'name': name, 'type': type, 'desc': description,
                'prompt': system_prompt, 'tools': json.dumps(tools_config),
                'model': json.dumps(model_config), 'uid': created_by
            }).fetchone()
            conn.commit()
            return _row_to_dict(row) if row else None
    except Exception as e:
        print(f'[agents] create_agent error: {e}')
        return None


def update_agent(agent_id: int, **kwargs) -> dict:
    """Update an agent's fields."""
    engine = _get_engine()
    allowed = {'name', 'type', 'description', 'system_prompt', 'tools_config',
               'model_config', 'is_active'}
    updates = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if not updates:
        return get_agent_by_id(agent_id)
    try:
        import json
        set_parts = []
        params = {'id': agent_id}
        for k, v in updates.items():
            if k in ('tools_config', 'model_config'):
                set_parts.append(f"{k} = CAST(:{k} AS jsonb)")
                params[k] = json.dumps(v)
            else:
                set_parts.append(f"{k} = :{k}")
                params[k] = v
        set_parts.append("updated_at = NOW()")
        set_clause = ', '.join(set_parts)
        with engine.connect() as conn:
            conn.execute(text(f"UPDATE agents SET {set_clause} WHERE id = :id"), params)
            conn.commit()
        return get_agent_by_id(agent_id)
    except Exception as e:
        print(f'[agents] update_agent error: {e}')
        return None


def delete_agent(agent_id: int) -> bool:
    """Delete an agent by ID."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM agents WHERE id = :id"), {'id': agent_id})
            conn.commit()
        return True
    except Exception as e:
        print(f'[agents] delete_agent error: {e}')
        return False


def increment_run_count(agent_id: int, status: str = 'success'):
    """Update run_count and last_run metadata after execution."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                UPDATE agents
                SET run_count = run_count + 1, last_run_at = NOW(), last_run_status = :status
                WHERE id = :id
            """), {'id': agent_id, 'status': status})
            conn.commit()
    except Exception as e:
        print(f'[agents] increment_run_count error: {e}')


def _row_to_dict(row) -> dict:
    """Convert a SQL row to dict."""
    if not row:
        return None
    return {
        'id': row[0], 'name': row[1], 'type': row[2], 'description': row[3],
        'system_prompt': row[4], 'tools_config': row[5] or [],
        'model_config': row[6] or {}, 'created_by': row[7],
        'created_at': row[8].isoformat() if row[8] else None,
        'updated_at': row[9].isoformat() if row[9] else None,
        'is_active': row[10], 'run_count': row[11],
        'last_run_at': row[12].isoformat() if row[12] else None,
        'last_run_status': row[13],
    }
