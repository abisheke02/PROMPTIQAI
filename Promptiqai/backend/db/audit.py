import os, json
from sqlalchemy import create_engine, text
import bcrypt
from crypto_utils import encrypt_value, decrypt_value

# Settings keys holding real credentials — encrypted at rest, decrypted on read.
SENSITIVE_SETTINGS_KEYS = {'databricks_token', 's3_access_key', 's3_secret_key'}

_engine = None

def _get_engine():
    global _engine
    if _engine is None:
        url = os.getenv('DB_URL', 'postgresql://admin:demo123@localhost:5432/promptiq')
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine

def init_db():
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id SERIAL PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS idx_conv_session ON conversations(session_id)"
            ))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    role TEXT NOT NULL,
                    password_hash TEXT,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """))
            conn.execute(text("""
                ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT
            """))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER,
                    query TEXT NOT NULL,
                    retrieved_doc_ids TEXT[],
                    timestamp TIMESTAMP DEFAULT NOW()
                )
            """))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """))
            # Seed demo users with hashed passwords
            demo_hash = bcrypt.hashpw('demo123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            for email, role in [
                ('analyst@demo.com', 'analyst'),
                ('manager@demo.com', 'manager'),
                ('admin@demo.com', 'admin'),
            ]:
                conn.execute(text("""
                    INSERT INTO users (email, role, password_hash)
                    VALUES (:e, :r, :h)
                    ON CONFLICT (email) DO UPDATE SET password_hash = EXCLUDED.password_hash
                """), {'e': email, 'r': role, 'h': demo_hash})
            conn.commit()
    except Exception as e:
        print(f'[db] init_db warning: {e}')


# ── Auth ──────────────────────────────────────────────────────────────────────

def verify_login(email: str, password: str):
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            row = conn.execute(text(
                "SELECT id, email, role, password_hash FROM users WHERE email = :e"
            ), {'e': email}).fetchone()
            if row and row[3] and bcrypt.checkpw(password.encode('utf-8'), row[3].encode('utf-8')):
                return {'id': row[0], 'email': row[1], 'role': row[2]}
    except Exception as e:
        print(f'[db] verify_login error: {e}')
    return None


# ── User management ───────────────────────────────────────────────────────────

def get_users():
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(text(
                "SELECT id, email, role, created_at FROM users ORDER BY created_at DESC"
            )).fetchall()
            return [{'id': r[0], 'email': r[1], 'role': r[2],
                     'created_at': r[3].isoformat() if r[3] else None} for r in rows]
    except Exception as e:
        print(f'[db] get_users error: {e}')
        return []

def create_user(email: str, password: str, role: str):
    engine = _get_engine()
    try:
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        with engine.connect() as conn:
            conn.execute(text("""
                INSERT INTO users (email, role, password_hash)
                VALUES (:e, :r, :h)
            """), {'e': email, 'r': role, 'h': hashed})
            conn.commit()
        return True
    except Exception as e:
        print(f'[db] create_user error: {e}')
        return False

def delete_user(user_id: int):
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM users WHERE id = :id"), {'id': user_id})
            conn.commit()
        return True
    except Exception as e:
        print(f'[db] delete_user error: {e}')
        return False

def update_user_role(user_id: int, role: str):
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("UPDATE users SET role = :r WHERE id = :id"), {'r': role, 'id': user_id})
            conn.commit()
        return True
    except Exception as e:
        print(f'[db] update_user_role error: {e}')
        return False


# ── Settings ──────────────────────────────────────────────────────────────────

def get_settings() -> dict:
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("SELECT key, value FROM settings")).fetchall()
            result = {}
            for k, v in rows:
                val = decrypt_value(v) if k in SENSITIVE_SETTINGS_KEYS else v
                # Non-string settings (e.g. db_sources, a list of dicts) are stored
                # as JSON — parse them back; plain strings just fail the parse
                # and pass through unchanged.
                try:
                    result[k] = json.loads(val)
                except (json.JSONDecodeError, TypeError):
                    result[k] = val
            return result
    except Exception as e:
        print(f'[db] get_settings error: {e}')
        return {}

def save_settings(data: dict):
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            for k, v in data.items():
                val = v if isinstance(v, str) else json.dumps(v)
                if k in SENSITIVE_SETTINGS_KEYS and val:
                    val = encrypt_value(val)
                conn.execute(text("""
                    INSERT INTO settings (key, value) VALUES (:k, :v)
                    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                """), {'k': k, 'v': val})
            conn.commit()
        return True
    except Exception as e:
        print(f'[db] save_settings error: {e}')
        return False


# ── Audit log ─────────────────────────────────────────────────────────────────

def log_query(user_id: int, query: str, doc_ids: list):
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                INSERT INTO audit_log (user_id, query, retrieved_doc_ids, timestamp)
                VALUES (:uid, :q, :docs, NOW())
            """), {'uid': user_id, 'q': query, 'docs': doc_ids})
            conn.commit()
    except Exception as e:
        print(f'[db] log_query error: {e}')

def get_stats() -> dict:
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            total_queries = conn.execute(text("SELECT COUNT(*) FROM audit_log")).scalar()
            queries_today = conn.execute(text(
                "SELECT COUNT(*) FROM audit_log WHERE timestamp::date = CURRENT_DATE"
            )).scalar()
            active_users = conn.execute(text(
                "SELECT COUNT(DISTINCT user_id) FROM audit_log WHERE timestamp > NOW() - INTERVAL '7 days'"
            )).scalar()
            recent = conn.execute(text("""
                SELECT a.query, a.retrieved_doc_ids, a.timestamp, u.email, u.role
                FROM audit_log a LEFT JOIN users u ON a.user_id = u.id
                ORDER BY a.timestamp DESC LIMIT 5
            """))
            recent_queries = [
                {'query': r[0], 'doc_count': len(r[1] or []),
                 'timestamp': r[2].isoformat() if r[2] else None,
                 'user_email': r[3], 'user_role': r[4]}
                for r in recent
            ]
        return {'total_queries': total_queries, 'queries_today': queries_today,
                'active_users': active_users, 'recent_queries': recent_queries}
    except Exception as e:
        print(f'[db] get_stats error: {e}')
        return {'total_queries': 0, 'queries_today': 0, 'active_users': 0, 'recent_queries': []}

def get_daily_stats(days: int = 7) -> list:
    """Return query counts per day for the last N days."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT DATE(timestamp) as day, COUNT(*) as count
                FROM audit_log
                WHERE timestamp >= NOW() - INTERVAL ':d days'
                GROUP BY DATE(timestamp)
                ORDER BY day ASC
            """.replace(':d', str(days)))).fetchall()
            return [{'date': str(r[0]), 'queries': r[1]} for r in rows]
    except Exception as e:
        print(f'[db] get_daily_stats error: {e}')
        return []


# ── Conversation memory ───────────────────────────────────────────────────────

def save_message(session_id: str, user_id: int, role: str, content: str):
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                INSERT INTO conversations (session_id, user_id, role, content)
                VALUES (:sid, :uid, :role, :content)
            """), {'sid': session_id, 'uid': user_id, 'role': role, 'content': content})
            conn.commit()
    except Exception as e:
        print(f'[db] save_message error: {e}')

def get_session_history(session_id: str, limit: int = 6) -> list:
    """Return last N messages for a session as [{role, content}]."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT role, content FROM conversations
                WHERE session_id = :sid
                ORDER BY created_at DESC LIMIT :lim
            """), {'sid': session_id, 'lim': limit}).fetchall()
            return [{'role': r[0], 'content': r[1]} for r in reversed(rows)]
    except Exception as e:
        print(f'[db] get_session_history error: {e}')
        return []

def get_history(user_id: int, role: str = 'analyst') -> list:
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            if role in ('manager', 'admin'):
                result = conn.execute(text("""
                    SELECT a.query, a.retrieved_doc_ids, a.timestamp, u.email, u.role
                    FROM audit_log a LEFT JOIN users u ON a.user_id = u.id
                    ORDER BY a.timestamp DESC LIMIT 500
                """))
            else:
                result = conn.execute(text("""
                    SELECT a.query, a.retrieved_doc_ids, a.timestamp, u.email, u.role
                    FROM audit_log a LEFT JOIN users u ON a.user_id = u.id
                    WHERE a.user_id = :uid ORDER BY a.timestamp DESC LIMIT 500
                """), {'uid': user_id})
            return [
                {'query': row[0], 'retrieved_doc_ids': row[1] or [],
                 'timestamp': row[2].isoformat() if row[2] else None,
                 'user_email': row[3], 'user_role': row[4]}
                for row in result
            ]
    except Exception as e:
        print(f'[db] get_history error: {e}')
        return []
