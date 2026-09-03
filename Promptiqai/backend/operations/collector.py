"""
Metrics Collector — background task that periodically collects system health data.

Runs every 60 seconds, collecting:
- CPU, memory, disk usage (via psutil)
- Elasticsearch cluster health + doc count
- Ollama model status + inference latency
- Postgres connection count
- API throughput metrics

Non-blocking: failures in any collector don't crash the app.
"""

import os, time, threading
from datetime import datetime
import requests

from .models import record_metrics_batch, create_alert, get_active_alerts

ES_URL = os.getenv('ELASTIC_URL', 'http://elasticsearch:9200')
OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://ollama:11434')
DB_URL = os.getenv('DB_URL', 'postgresql://admin:demo123@localhost:5432/promptiq')
COLLECT_INTERVAL = int(os.getenv('METRICS_INTERVAL', '60'))

_collector_running = False
_collector_thread = None


def start_collector():
    """Start the background metrics collection thread."""
    global _collector_running, _collector_thread
    if _collector_running:
        return

    _collector_running = True
    _collector_thread = threading.Thread(target=_collection_loop, daemon=True)
    _collector_thread.start()
    print('[ops] Metrics collector started')


def stop_collector():
    """Stop the metrics collection thread."""
    global _collector_running
    _collector_running = False


def _collection_loop():
    """Main collection loop — runs every COLLECT_INTERVAL seconds."""
    # Wait a bit for services to start
    time.sleep(10)

    while _collector_running:
        try:
            metrics = []
            metrics += _collect_system_metrics()
            metrics += _collect_elasticsearch_metrics()
            metrics += _collect_ollama_metrics()
            metrics += _collect_postgres_metrics()

            if metrics:
                record_metrics_batch(metrics)

            # Check for alert conditions
            _check_alert_conditions(metrics)

        except Exception as e:
            print(f'[ops] Collector error (non-fatal): {e}')

        time.sleep(COLLECT_INTERVAL)


def _collect_system_metrics() -> list:
    """Collect CPU, memory, disk usage."""
    metrics = []
    try:
        import psutil

        # CPU
        cpu_percent = psutil.cpu_percent(interval=1)
        metrics.append({'name': 'cpu_percent', 'value': cpu_percent, 'unit': '%', 'component': 'system'})

        # Memory
        mem = psutil.virtual_memory()
        metrics.append({'name': 'memory_percent', 'value': mem.percent, 'unit': '%', 'component': 'system'})
        metrics.append({'name': 'memory_used_gb', 'value': round(mem.used / (1024**3), 2), 'unit': 'GB', 'component': 'system'})

        # Disk
        disk = psutil.disk_usage('/')
        metrics.append({'name': 'disk_percent', 'value': disk.percent, 'unit': '%', 'component': 'system'})
        metrics.append({'name': 'disk_used_gb', 'value': round(disk.used / (1024**3), 2), 'unit': 'GB', 'component': 'system'})

    except ImportError:
        # psutil not installed — record placeholder
        metrics.append({'name': 'cpu_percent', 'value': 0, 'unit': '%', 'component': 'system'})
        metrics.append({'name': 'memory_percent', 'value': 0, 'unit': '%', 'component': 'system'})
    except Exception as e:
        print(f'[ops] System metrics error: {e}')

    return metrics


def _collect_elasticsearch_metrics() -> list:
    """Collect Elasticsearch cluster health and document count."""
    metrics = []
    try:
        # Cluster health
        health = requests.get(f'{ES_URL}/_cluster/health', timeout=5).json()
        status_map = {'green': 1.0, 'yellow': 0.5, 'red': 0.0}
        status_value = status_map.get(health.get('status', 'red'), 0.0)
        metrics.append({'name': 'service_healthy', 'value': status_value, 'unit': '', 'component': 'elasticsearch'})
        metrics.append({'name': 'cluster_status', 'value': status_value, 'unit': '', 'component': 'elasticsearch'})
        metrics.append({'name': 'active_shards', 'value': health.get('active_shards', 0), 'unit': '', 'component': 'elasticsearch'})

        # Document count
        try:
            count_resp = requests.get(f'{ES_URL}/promptiq_docs/_count', timeout=5).json()
            doc_count = count_resp.get('count', 0)
            metrics.append({'name': 'doc_count', 'value': doc_count, 'unit': 'docs', 'component': 'elasticsearch'})
        except Exception:
            pass

        # Index size
        try:
            stats = requests.get(f'{ES_URL}/promptiq_docs/_stats/store', timeout=5).json()
            size_bytes = stats.get('_all', {}).get('primaries', {}).get('store', {}).get('size_in_bytes', 0)
            size_mb = round(size_bytes / (1024 * 1024), 2)
            metrics.append({'name': 'index_size_mb', 'value': size_mb, 'unit': 'MB', 'component': 'elasticsearch'})
        except Exception:
            pass

    except requests.RequestException:
        metrics.append({'name': 'service_healthy', 'value': 0.0, 'unit': '', 'component': 'elasticsearch'})
    except Exception as e:
        print(f'[ops] Elasticsearch metrics error: {e}')

    return metrics


def _collect_ollama_metrics() -> list:
    """Collect Ollama model status and inference latency."""
    metrics = []
    try:
        # Model availability
        resp = requests.get(f'{OLLAMA_URL}/api/tags', timeout=5)
        if resp.status_code == 200:
            models_list = resp.json().get('models', [])
            metrics.append({'name': 'service_healthy', 'value': 1.0, 'unit': '', 'component': 'ollama'})
            metrics.append({'name': 'loaded_models', 'value': len(models_list), 'unit': '', 'component': 'ollama'})

            # Quick inference latency test
            start = time.time()
            test_resp = requests.post(f'{OLLAMA_URL}/api/generate', json={
                'model': 'llama3', 'prompt': 'hi', 'stream': False,
                'options': {'num_predict': 1}
            }, timeout=30)
            latency_ms = (time.time() - start) * 1000
            if test_resp.status_code == 200:
                metrics.append({'name': 'inference_latency_ms', 'value': round(latency_ms, 1), 'unit': 'ms', 'component': 'ollama'})
        else:
            metrics.append({'name': 'service_healthy', 'value': 0.0, 'unit': '', 'component': 'ollama'})

    except requests.RequestException:
        metrics.append({'name': 'service_healthy', 'value': 0.0, 'unit': '', 'component': 'ollama'})
    except Exception as e:
        print(f'[ops] Ollama metrics error: {e}')

    return metrics


def _collect_postgres_metrics() -> list:
    """Collect Postgres connection and table stats."""
    metrics = []
    try:
        import psycopg2
        from psycopg2.extras import RealDictCursor
        conn = psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)
        with conn.cursor() as cur:
            # Active connections
            cur.execute("SELECT COUNT(*) as count FROM pg_stat_activity WHERE state = 'active'")
            active = cur.fetchone()['count']
            metrics.append({'name': 'active_connections', 'value': active, 'unit': '', 'component': 'postgres'})
            metrics.append({'name': 'service_healthy', 'value': 1.0, 'unit': '', 'component': 'postgres'})

            # Total queries from audit log
            cur.execute("SELECT COUNT(*) as count FROM audit_queries")
            total_queries = cur.fetchone()['count']
            metrics.append({'name': 'total_audit_queries', 'value': total_queries, 'unit': '', 'component': 'postgres'})

            # DB size
            cur.execute("SELECT pg_database_size(current_database()) as size")
            db_size_mb = round(cur.fetchone()['size'] / (1024 * 1024), 2)
            metrics.append({'name': 'database_size_mb', 'value': db_size_mb, 'unit': 'MB', 'component': 'postgres'})

        conn.close()
    except Exception as e:
        metrics.append({'name': 'service_healthy', 'value': 0.0, 'unit': '', 'component': 'postgres'})
        print(f'[ops] Postgres metrics error: {e}')

    return metrics


def _check_alert_conditions(metrics: list):
    """Check collected metrics against thresholds and create alerts if needed."""
    for m in metrics:
        name = m['name']
        value = m['value']
        component = m['component']

        # High CPU
        if name == 'cpu_percent' and value > 90:
            create_alert('warning', f'High CPU usage: {value}%', component,
                        {'metric': name, 'value': value, 'threshold': 90})

        # High memory
        if name == 'memory_percent' and value > 90:
            create_alert('warning', f'High memory usage: {value}%', component,
                        {'metric': name, 'value': value, 'threshold': 90})

        # Disk critical
        if name == 'disk_percent' and value > 95:
            create_alert('critical', f'Disk almost full: {value}%', component,
                        {'metric': name, 'value': value, 'threshold': 95})
        elif name == 'disk_percent' and value > 85:
            create_alert('warning', f'Disk usage high: {value}%', component,
                        {'metric': name, 'value': value, 'threshold': 85})

        # Service down
        if name == 'service_healthy' and value == 0.0:
            create_alert('critical', f'{component.title()} service is unreachable', component,
                        {'metric': name, 'value': value})

        # High Ollama latency
        if name == 'inference_latency_ms' and value > 30000:
            create_alert('warning', f'High LLM inference latency: {round(value/1000, 1)}s', component,
                        {'metric': name, 'value': value, 'threshold': 30000})


def collect_once() -> list:
    """Run a single collection cycle and return metrics (for manual/API trigger)."""
    metrics = []
    metrics += _collect_system_metrics()
    metrics += _collect_elasticsearch_metrics()
    metrics += _collect_ollama_metrics()
    metrics += _collect_postgres_metrics()
    if metrics:
        record_metrics_batch(metrics)
    return metrics
