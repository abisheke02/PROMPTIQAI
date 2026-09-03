"""
Operations Monitoring API routes.
Health checks, metrics history, alerts management, and system summary.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from typing import Optional
from . import models
from .collector import collect_once
import os, requests

router = APIRouter(prefix='/operations', tags=['Operations'])

ES_URL = os.getenv('ELASTIC_URL', 'http://elasticsearch:9200')
OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://ollama:11434')


# ── Auth (self-contained, same convention as other new routers) ──────────────

SECRET_KEY = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {'id': int(payload['sub']), 'email': payload['email'], 'role': payload['role']}
    except JWTError:
        raise HTTPException(status_code=401, detail='Invalid or expired token')


# ── Health ───────────────────────────────────────────────────────────────────

@router.get('/health')
async def comprehensive_health(user=Depends(get_current_user)):
    """
    Comprehensive health check of all services.
    Returns status for each component: elasticsearch, ollama, postgres, backend.
    """
    services = {}

    # Elasticsearch
    try:
        resp = requests.get(f'{ES_URL}/_cluster/health', timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            services['elasticsearch'] = {
                'status': data.get('status', 'unknown'),
                'healthy': data.get('status') in ('green', 'yellow'),
                'cluster_name': data.get('cluster_name', ''),
                'active_shards': data.get('active_shards', 0),
                'node_count': data.get('number_of_nodes', 0),
            }
        else:
            services['elasticsearch'] = {'status': 'error', 'healthy': False}
    except Exception as e:
        services['elasticsearch'] = {'status': 'unreachable', 'healthy': False, 'error': str(e)[:100]}

    # Ollama
    try:
        resp = requests.get(f'{OLLAMA_URL}/api/tags', timeout=5)
        if resp.status_code == 200:
            models_list = resp.json().get('models', [])
            services['ollama'] = {
                'status': 'healthy',
                'healthy': True,
                'models': [m['name'] for m in models_list],
                'model_count': len(models_list),
            }
        else:
            services['ollama'] = {'status': 'error', 'healthy': False}
    except Exception as e:
        services['ollama'] = {'status': 'unreachable', 'healthy': False, 'error': str(e)[:100]}

    # Postgres
    try:
        import psycopg2
        db_url = os.getenv('DB_URL', 'postgresql://admin:demo123@localhost:5432/promptiq')
        conn = psycopg2.connect(db_url)
        conn.close()
        services['postgres'] = {'status': 'healthy', 'healthy': True}
    except Exception as e:
        services['postgres'] = {'status': 'unreachable', 'healthy': False, 'error': str(e)[:100]}

    # Backend (self)
    services['backend'] = {'status': 'healthy', 'healthy': True, 'version': '1.0'}

    # Overall status
    all_healthy = all(s.get('healthy') for s in services.values())
    overall = 'healthy' if all_healthy else 'degraded'

    return {
        'overall_status': overall,
        'services': services,
        'timestamp': __import__('datetime').datetime.utcnow().isoformat(),
    }


# ── Metrics ──────────────────────────────────────────────────────────────────

@router.get('/metrics')
async def get_metrics(
    component: Optional[str] = None,
    metric_name: Optional[str] = None,
    hours: int = Query(24, ge=1, le=168),
    limit: int = Query(200, ge=1, le=1000),
    user=Depends(get_current_user)
):
    """Get time-series metrics. Filterable by component and time range."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(403, 'Admin or manager role required')

    history = models.get_metrics_history(
        component=component, metric_name=metric_name,
        hours=hours, limit=limit
    )
    latest = models.get_latest_metrics(component=component)

    return {
        'history': history,
        'latest': latest,
        'count': len(history),
        'time_range_hours': hours,
    }


@router.get('/metrics/{component}')
async def get_component_metrics(
    component: str,
    hours: int = Query(24, ge=1, le=168),
    user=Depends(get_current_user)
):
    """Get metrics for a specific component."""
    valid_components = ['elasticsearch', 'ollama', 'postgres', 'backend', 'system']
    if component not in valid_components:
        raise HTTPException(400, f"Invalid component. Must be one of: {valid_components}")

    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(403, 'Admin or manager role required')

    history = models.get_metrics_history(component=component, hours=hours)
    latest = models.get_latest_metrics(component=component)

    return {
        'component': component,
        'history': history,
        'latest': latest,
        'count': len(history),
    }


@router.post('/metrics/collect')
async def trigger_collection(user=Depends(get_current_user)):
    """Manually trigger a metrics collection cycle. Admin only."""
    if user['role'] != 'admin':
        raise HTTPException(403, 'Admin role required')

    metrics = collect_once()
    return {'message': 'Collection completed', 'metrics_recorded': len(metrics)}


# ── Alerts ───────────────────────────────────────────────────────────────────

@router.get('/alerts')
async def get_alerts(user=Depends(get_current_user)):
    """Get all active (unresolved) alerts."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(403, 'Admin or manager role required')

    alerts = models.get_active_alerts()
    return {'alerts': alerts, 'count': len(alerts)}


@router.post('/alerts/{alert_id}/acknowledge')
async def acknowledge_alert(alert_id: int, user=Depends(get_current_user)):
    """Acknowledge an alert (marks it as seen)."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(403, 'Admin or manager role required')

    alert = models.acknowledge_alert(alert_id, user['id'])
    if not alert:
        raise HTTPException(404, 'Alert not found')
    return {'message': 'Alert acknowledged', 'alert': alert}


@router.post('/alerts/{alert_id}/resolve')
async def resolve_alert(alert_id: int, user=Depends(get_current_user)):
    """Resolve an alert (closes it)."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(403, 'Admin or manager role required')

    alert = models.resolve_alert(alert_id)
    if not alert:
        raise HTTPException(404, 'Alert not found')
    return {'message': 'Alert resolved', 'alert': alert}


# ── Summary ──────────────────────────────────────────────────────────────────

@router.get('/summary')
async def get_summary(user=Depends(get_current_user)):
    """
    Executive summary: uptime %, average response time, query count, error rate.
    """
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(403, 'Admin or manager role required')

    summary = models.get_system_health_summary()
    return summary
