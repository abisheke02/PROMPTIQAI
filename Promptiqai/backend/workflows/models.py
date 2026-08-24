"""
Workflow Database Models — CRUD for workflows and their execution history.
Uses the same raw SQL + engine pattern as the rest of the app.
"""

import os, json
from sqlalchemy import create_engine, text
from datetime import datetime

_engine = None

def _get_engine():
    global _engine
    if _engine is None:
        url = os.getenv('DB_URL', 'postgresql://admin:demo123@localhost:5432/promptiq')
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine


def init_workflows_db():
    """Create workflows and workflow_executions tables."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("""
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
                )
            """))
            conn.execute(text("""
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
                )
            """))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS idx_wf_exec_workflow ON workflow_executions(workflow_id)"
            ))
            conn.commit()
    except Exception as e:
        print(f'[workflows] init_workflows_db error: {e}')


# ── Workflow CRUD ─────────────────────────────────────────────────────────────

def get_all_workflows() -> list:
    """Fetch all workflows with latest execution stats."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT w.id, w.name, w.description, w.agent_id, w.schedule_cron,
                       w.tools, w.trigger_type, w.is_active, w.created_by,
                       w.created_at, w.updated_at,
                       (SELECT COUNT(*) FROM workflow_executions WHERE workflow_id = w.id) as exec_count,
                       (SELECT COUNT(*) FROM workflow_executions WHERE workflow_id = w.id AND status = 'success') as success_count,
                       (SELECT status FROM workflow_executions WHERE workflow_id = w.id ORDER BY started_at DESC LIMIT 1) as last_status,
                       (SELECT started_at FROM workflow_executions WHERE workflow_id = w.id ORDER BY started_at DESC LIMIT 1) as last_run,
                       a.name as agent_name
                FROM workflows w
                LEFT JOIN agents a ON w.agent_id = a.id
                ORDER BY w.created_at DESC
            """)).fetchall()
            return [_workflow_row_to_dict(r) for r in rows]
    except Exception as e:
        print(f'[workflows] get_all_workflows error: {e}')
        return []


def get_workflow_by_id(workflow_id: int) -> dict:
    """Fetch a single workflow by ID."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            row = conn.execute(text("""
                SELECT w.id, w.name, w.description, w.agent_id, w.schedule_cron,
                       w.tools, w.trigger_type, w.is_active, w.created_by,
                       w.created_at, w.updated_at,
                       (SELECT COUNT(*) FROM workflow_executions WHERE workflow_id = w.id) as exec_count,
                       (SELECT COUNT(*) FROM workflow_executions WHERE workflow_id = w.id AND status = 'success') as success_count,
                       (SELECT status FROM workflow_executions WHERE workflow_id = w.id ORDER BY started_at DESC LIMIT 1) as last_status,
                       (SELECT started_at FROM workflow_executions WHERE workflow_id = w.id ORDER BY started_at DESC LIMIT 1) as last_run,
                       a.name as agent_name
                FROM workflows w
                LEFT JOIN agents a ON w.agent_id = a.id
                WHERE w.id = :id
            """), {'id': workflow_id}).fetchone()
            return _workflow_row_to_dict(row) if row else None
    except Exception as e:
        print(f'[workflows] get_workflow_by_id error: {e}')
        return None


def create_workflow(name: str, description: str, agent_id: int, schedule_cron: str,
                    tools: list, trigger_type: str, created_by: int) -> dict:
    """Create a new workflow."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            row = conn.execute(text("""
                INSERT INTO workflows (name, description, agent_id, schedule_cron,
                                       tools, trigger_type, created_by)
                VALUES (:name, :desc, :agent_id, :cron, CAST(:tools AS jsonb), :trigger, :uid)
                RETURNING id
            """), {
                'name': name, 'desc': description, 'agent_id': agent_id,
                'cron': schedule_cron, 'tools': json.dumps(tools),
                'trigger': trigger_type, 'uid': created_by
            }).fetchone()
            conn.commit()
            if row:
                return get_workflow_by_id(row[0])
        return None
    except Exception as e:
        print(f'[workflows] create_workflow error: {e}')
        return None


def update_workflow(workflow_id: int, **kwargs) -> dict:
    """Update a workflow's fields."""
    engine = _get_engine()
    allowed = {'name', 'description', 'agent_id', 'schedule_cron', 'tools',
               'trigger_type', 'is_active'}
    updates = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if not updates:
        return get_workflow_by_id(workflow_id)
    try:
        set_parts = []
        params = {'id': workflow_id}
        for k, v in updates.items():
            if k == 'tools':
                set_parts.append(f"{k} = CAST(:{k} AS jsonb)")
                params[k] = json.dumps(v)
            else:
                set_parts.append(f"{k} = :{k}")
                params[k] = v
        set_parts.append("updated_at = NOW()")
        set_clause = ', '.join(set_parts)
        with engine.connect() as conn:
            conn.execute(text(f"UPDATE workflows SET {set_clause} WHERE id = :id"), params)
            conn.commit()
        return get_workflow_by_id(workflow_id)
    except Exception as e:
        print(f'[workflows] update_workflow error: {e}')
        return None


def delete_workflow(workflow_id: int) -> bool:
    """Delete a workflow and its executions."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM workflows WHERE id = :id"), {'id': workflow_id})
            conn.commit()
        return True
    except Exception as e:
        print(f'[workflows] delete_workflow error: {e}')
        return False


# ── Execution tracking ────────────────────────────────────────────────────────

def create_execution(workflow_id: int, triggered_by: str = 'manual') -> int:
    """Start a new execution record. Returns the execution ID."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            row = conn.execute(text("""
                INSERT INTO workflow_executions (workflow_id, status, triggered_by)
                VALUES (:wid, 'running', :trigger)
                RETURNING id
            """), {'wid': workflow_id, 'trigger': triggered_by}).fetchone()
            conn.commit()
            return row[0] if row else None
    except Exception as e:
        print(f'[workflows] create_execution error: {e}')
        return None


def complete_execution(execution_id: int, status: str, result_summary: str,
                       tokens_used: int = 0, duration_ms: int = 0,
                       tools_used: list = None, error_message: str = ''):
    """Mark an execution as completed."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                UPDATE workflow_executions
                SET status = :status, completed_at = NOW(), result_summary = :summary,
                    tokens_used = :tokens, duration_ms = :duration,
                    tools_used = CAST(:tools AS jsonb), error_message = :error
                WHERE id = :id
            """), {
                'id': execution_id, 'status': status, 'summary': result_summary,
                'tokens': tokens_used, 'duration': duration_ms,
                'tools': json.dumps(tools_used or []), 'error': error_message
            })
            conn.commit()
    except Exception as e:
        print(f'[workflows] complete_execution error: {e}')


def get_executions(workflow_id: int, limit: int = 20) -> list:
    """Get execution history for a workflow."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT id, workflow_id, status, started_at, completed_at,
                       result_summary, error_message, tokens_used, duration_ms,
                       triggered_by, tools_used
                FROM workflow_executions
                WHERE workflow_id = :wid
                ORDER BY started_at DESC
                LIMIT :lim
            """), {'wid': workflow_id, 'lim': limit}).fetchall()
            return [_exec_row_to_dict(r) for r in rows]
    except Exception as e:
        print(f'[workflows] get_executions error: {e}')
        return []


# ── Row converters ────────────────────────────────────────────────────────────

def _workflow_row_to_dict(row) -> dict:
    if not row:
        return None
    return {
        'id': row[0], 'name': row[1], 'description': row[2], 'agent_id': row[3],
        'schedule_cron': row[4], 'tools': row[5] or [], 'trigger_type': row[6],
        'is_active': row[7], 'created_by': row[8],
        'created_at': row[9].isoformat() if row[9] else None,
        'updated_at': row[10].isoformat() if row[10] else None,
        'exec_count': row[11] or 0, 'success_count': row[12] or 0,
        'last_status': row[13], 'last_run': row[14].isoformat() if row[14] else None,
        'agent_name': row[15],
        'success_rate': round((row[12] or 0) / max(row[11] or 1, 1) * 100),
    }


def _exec_row_to_dict(row) -> dict:
    if not row:
        return None
    return {
        'id': row[0], 'workflow_id': row[1], 'status': row[2],
        'started_at': row[3].isoformat() if row[3] else None,
        'completed_at': row[4].isoformat() if row[4] else None,
        'result_summary': row[5], 'error_message': row[6],
        'tokens_used': row[7], 'duration_ms': row[8],
        'triggered_by': row[9], 'tools_used': row[10] or [],
    }
