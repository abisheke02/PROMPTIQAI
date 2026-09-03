"""
Operations monitoring DB operations.
System metrics storage, alert management, and health summaries.
"""

import os
from datetime import datetime, timedelta
from typing import Optional, List
import psycopg2
from psycopg2.extras import RealDictCursor

DB_URL = os.getenv('DB_URL', 'postgresql://admin:demo123@localhost:5432/promptiq')


def _conn():
    return psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)


# ── Metrics ──────────────────────────────────────────────────────────────────

def record_metric(metric_name: str, metric_value: float, unit: str = '',
                  component: str = 'system') -> None:
    """Record a system metric data point."""
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO system_metrics (metric_name, metric_value, unit, component)
                VALUES (%s, %s, %s, %s)
            """, (metric_name, metric_value, unit, component))
            conn.commit()


def record_metrics_batch(metrics: List[dict]) -> None:
    """Record multiple metrics at once (efficient batch insert)."""
    if not metrics:
        return
    with _conn() as conn:
        with conn.cursor() as cur:
            values = [(m['name'], m['value'], m.get('unit', ''), m.get('component', 'system'))
                      for m in metrics]
            cur.executemany("""
                INSERT INTO system_metrics (metric_name, metric_value, unit, component)
                VALUES (%s, %s, %s, %s)
            """, values)
            conn.commit()


def get_metrics_history(component: str = None, metric_name: str = None,
                        hours: int = 24, limit: int = 500) -> list:
    """Get metric history for a component or specific metric."""
    since = datetime.utcnow() - timedelta(hours=hours)
    conditions = ["timestamp >= %s"]
    params = [since]

    if component:
        conditions.append("component = %s")
        params.append(component)
    if metric_name:
        conditions.append("metric_name = %s")
        params.append(metric_name)

    where = " AND ".join(conditions)

    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                SELECT metric_name, metric_value, unit, component, timestamp
                FROM system_metrics
                WHERE {where}
                ORDER BY timestamp DESC
                LIMIT %s
            """, params + [limit])
            return [dict(r) for r in cur.fetchall()]


def get_latest_metrics(component: str = None) -> list:
    """Get the most recent value for each metric (per component)."""
    with _conn() as conn:
        with conn.cursor() as cur:
            if component:
                cur.execute("""
                    SELECT DISTINCT ON (metric_name) metric_name, metric_value, unit, component, timestamp
                    FROM system_metrics
                    WHERE component = %s
                    ORDER BY metric_name, timestamp DESC
                """, (component,))
            else:
                cur.execute("""
                    SELECT DISTINCT ON (component, metric_name)
                        metric_name, metric_value, unit, component, timestamp
                    FROM system_metrics
                    ORDER BY component, metric_name, timestamp DESC
                """)
            return [dict(r) for r in cur.fetchall()]


def cleanup_old_metrics(days: int = 7) -> int:
    """Delete metrics older than N days to prevent unbounded growth."""
    cutoff = datetime.utcnow() - timedelta(days=days)
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM system_metrics WHERE timestamp < %s", (cutoff,))
            count = cur.rowcount
            conn.commit()
            return count


# ── Alerts ───────────────────────────────────────────────────────────────────

def create_alert(severity: str, message: str, component: str,
                 details: dict = None) -> dict:
    """Create a new operational alert."""
    import json
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO alerts (severity, message, component, details)
                VALUES (%s, %s, %s, %s::jsonb)
                RETURNING *
            """, (severity, message, component, json.dumps(details or {})))
            alert = dict(cur.fetchone())
            conn.commit()
            return alert


def get_active_alerts() -> list:
    """Get all unresolved alerts, ordered by severity and time."""
    severity_order = "CASE severity WHEN 'critical' THEN 1 WHEN 'warning' THEN 2 ELSE 3 END"
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                SELECT * FROM alerts
                WHERE is_active = true AND resolved_at IS NULL
                ORDER BY {severity_order}, triggered_at DESC
            """)
            return [dict(r) for r in cur.fetchall()]


def acknowledge_alert(alert_id: int, user_id: int) -> Optional[dict]:
    """Mark alert as acknowledged."""
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE alerts SET acknowledged_by = %s, acknowledged_at = NOW()
                WHERE id = %s RETURNING *
            """, (user_id, alert_id))
            row = cur.fetchone()
            conn.commit()
            return dict(row) if row else None


def resolve_alert(alert_id: int) -> Optional[dict]:
    """Mark alert as resolved."""
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE alerts SET resolved_at = NOW(), is_active = false
                WHERE id = %s RETURNING *
            """, (alert_id,))
            row = cur.fetchone()
            conn.commit()
            return dict(row) if row else None


def get_system_health_summary() -> dict:
    """Get executive summary of system health."""
    with _conn() as conn:
        with conn.cursor() as cur:
            # Active alerts count by severity
            cur.execute("""
                SELECT severity, COUNT(*) as count FROM alerts
                WHERE is_active = true AND resolved_at IS NULL
                GROUP BY severity
            """)
            alert_counts = {r['severity']: r['count'] for r in cur.fetchall()}

            # Metrics from last hour for uptime calc
            one_hour_ago = datetime.utcnow() - timedelta(hours=1)
            cur.execute("""
                SELECT COUNT(*) as total_checks,
                       SUM(CASE WHEN metric_value >= 1 THEN 1 ELSE 0 END) as healthy_checks
                FROM system_metrics
                WHERE metric_name = 'service_healthy' AND timestamp >= %s
            """, (one_hour_ago,))
            uptime_row = cur.fetchone()
            total_checks = uptime_row['total_checks'] or 1
            healthy_checks = uptime_row['healthy_checks'] or total_checks
            uptime_pct = round((healthy_checks / total_checks) * 100, 1)

            # Total queries today
            cur.execute("""
                SELECT COUNT(*) as queries_today FROM audit_queries
                WHERE timestamp >= CURRENT_DATE
            """)
            queries_today = cur.fetchone()['queries_today']

            # Average response time (from metrics)
            cur.execute("""
                SELECT AVG(metric_value) as avg_response_time
                FROM system_metrics
                WHERE metric_name = 'api_response_time_ms' AND timestamp >= %s
            """, (one_hour_ago,))
            avg_resp = cur.fetchone()['avg_response_time']

            return {
                'uptime_percent': uptime_pct,
                'alerts': alert_counts,
                'total_active_alerts': sum(alert_counts.values()),
                'queries_today': queries_today,
                'avg_response_time_ms': round(avg_resp, 1) if avg_resp else 0,
                'status': 'critical' if alert_counts.get('critical', 0) > 0
                          else 'warning' if alert_counts.get('warning', 0) > 0
                          else 'healthy',
            }
