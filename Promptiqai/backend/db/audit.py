import os
from sqlalchemy import create_engine, text

_engine = None

def _get_engine():
    global _engine
    if _engine is None:
        url = os.getenv('DB_URL', 'postgresql://admin:demo123@localhost:5432/promptiq')
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine

def init_db():
    """Create tables if they don't exist (fallback if init.sql didn't run)."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    role TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW()
                )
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
            # Seed demo users
            for email, role in [
                ('analyst@demo.com', 'analyst'),
                ('manager@demo.com', 'manager'),
                ('admin@demo.com', 'admin'),
            ]:
                conn.execute(text(
                    "INSERT INTO users (email, role) VALUES (:e, :r) ON CONFLICT (email) DO NOTHING"
                ), {'e': email, 'r': role})
            conn.commit()
    except Exception as e:
        print(f'[db] init_db warning: {e}')

def log_query(user_id: int, query: str, doc_ids: list):
    """Write a query to the audit log."""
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
    """Return platform-wide stats for the dashboard."""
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
                FROM audit_log a
                LEFT JOIN users u ON a.user_id = u.id
                ORDER BY a.timestamp DESC LIMIT 5
            """))
            recent_queries = [
                {
                    'query': r[0],
                    'doc_count': len(r[1] or []),
                    'timestamp': r[2].isoformat() if r[2] else None,
                    'user_email': r[3],
                    'user_role': r[4],
                }
                for r in recent
            ]
        return {
            'total_queries': total_queries,
            'queries_today': queries_today,
            'active_users': active_users,
            'recent_queries': recent_queries,
        }
    except Exception as e:
        print(f'[db] get_stats error: {e}')
        return {'total_queries': 0, 'queries_today': 0, 'active_users': 0, 'recent_queries': []}

def get_history(user_id: int, role: str = 'analyst') -> list:
    """Return audit log. Managers and admins see all users; analysts see only their own."""
    engine = _get_engine()
    try:
        with engine.connect() as conn:
            if role in ('manager', 'admin'):
                result = conn.execute(text("""
                    SELECT a.query, a.retrieved_doc_ids, a.timestamp, u.email, u.role
                    FROM audit_log a
                    LEFT JOIN users u ON a.user_id = u.id
                    ORDER BY a.timestamp DESC
                    LIMIT 200
                """))
            else:
                result = conn.execute(text("""
                    SELECT a.query, a.retrieved_doc_ids, a.timestamp, u.email, u.role
                    FROM audit_log a
                    LEFT JOIN users u ON a.user_id = u.id
                    WHERE a.user_id = :uid
                    ORDER BY a.timestamp DESC
                    LIMIT 200
                """), {'uid': user_id})
            return [
                {
                    'query': row[0],
                    'retrieved_doc_ids': row[1] or [],
                    'timestamp': row[2].isoformat() if row[2] else None,
                    'user_email': row[3],
                    'user_role': row[4],
                }
                for row in result
            ]
    except Exception as e:
        print(f'[db] get_history error: {e}')
        return []
