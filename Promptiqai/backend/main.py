import os, io, json, time as _time
from typing import Optional, Dict

from connectors.jira  import get_jira
from connectors.hrms  import get_hrms, get_leave_report_demo, get_headcount_demo, DEMO_LEAVE_DATA, DEMO_HEADCOUNT
from connectors.s3    import get_s3, reload_s3_from_settings
from connectors.generic_db import get_generic_db, reload_generic_db, build_connection_string, DB_TYPES
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from jose import jwt, JWTError
from datetime import datetime, timedelta
import requests as _req

from db.audit import (
    log_query, get_history, get_stats, get_daily_stats, init_db,
    verify_login, get_users, create_user, delete_user, update_user_role,
    get_settings, save_settings,
    save_message, get_session_history,
)
from agents.router import router as agents_router
from workflows.router import router as workflows_router
from industries.router import router as industries_router
from tenants.router import router as tenants_router
from auth.router import router as sso_router
from identity.router import router as identity_router
from operations.router import router as operations_router

from rag.pipeline import rag_query
from rag.agent   import agentic_query

SECRET_KEY   = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM    = os.getenv('JWT_ALGORITHM', 'HS256')
EXPIRE_HOURS = int(os.getenv('JWT_EXPIRE_HOURS', '8'))
ES_URL       = os.getenv('ELASTIC_URL', 'http://elasticsearch:9200')
OLLAMA_URL   = os.getenv('OLLAMA_URL',  'http://ollama:11434')
INDEX        = 'promptiq_docs'

app = FastAPI(title='EnterpriseIQ API', version='1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*'],
)

# ── Register Phase 3 routers ─────────────────────────────────────────────────
app.include_router(agents_router)
app.include_router(workflows_router)
app.include_router(industries_router)
app.include_router(tenants_router)
app.include_router(sso_router)
app.include_router(identity_router)
app.include_router(operations_router)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')

def create_token(user_id: int, email: str, role: str) -> str:
    payload = {'sub': str(user_id), 'email': email, 'role': role,
               'exp': datetime.utcnow() + timedelta(hours=EXPIRE_HOURS)}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {'id': int(payload['sub']), 'email': payload['email'], 'role': payload['role']}
    except JWTError:
        raise HTTPException(status_code=401, detail='Invalid or expired token')

def require_admin(user=Depends(get_current_user)):
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    return user

def require_admin_or_manager(user=Depends(get_current_user)):
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')
    return user

@app.on_event('startup')
async def startup():
    init_db()
    # Initialize Phase 3 tables
    from agents.models import init_agents_db
    from agents.presets import seed_preset_agents
    from workflows.models import init_workflows_db
    from workflows.scheduler import load_all_schedules
    init_agents_db()
    seed_preset_agents()
    init_workflows_db()
    load_all_schedules()
    # Phase 5: Start operations metrics collector
    try:
        from operations.collector import start_collector
        start_collector()
        print('[startup] Operations metrics collector started')
    except Exception as e:
        print(f'[startup] Metrics collector failed to start: {e}')
    # Pre-load both models into Ollama so no cold-start on first query
    import threading
    def _warmup():
        try:
            import requests as _r
            # 1. Load embedding model first
            _r.post(f'{OLLAMA_URL}/api/embeddings',
                json={'model': 'nomic-embed-text', 'prompt': 'warmup'},
                timeout=60)
            print('[startup] nomic-embed-text warm')
            # 2. Load LLM
            _r.post(f'{OLLAMA_URL}/api/generate',
                json={'model': 'llama3', 'prompt': 'hi', 'stream': False,
                      'options': {'num_predict': 1}, 'keep_alive': -1},
                timeout=120)
            print('[startup] llama3 warm')
        except Exception as e:
            print(f'[startup] warmup failed: {e}')
    threading.Thread(target=_warmup, daemon=True).start()

# ── Health ────────────────────────────────────────────────────────────────────
@app.get('/health')
async def health():
    return {'status': 'ok', 'version': '1.0'}

# ── Auth ──────────────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str

@app.post('/auth/login')
def login(req: LoginRequest):
    user = verify_login(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    return {'token': create_token(user['id'], user['email'], user['role']),
            'role': user['role'], 'email': user['email']}

# ── Query ─────────────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    question:   str
    department: str = None
    session_id: str = None
    use_agent:  bool = True   # set False to force plain RAG

@app.post('/query')
async def query(req: QueryRequest, user=Depends(get_current_user)):
    history = get_session_history(req.session_id) if req.session_id else []

    if req.session_id:
        save_message(req.session_id, user['id'], 'user', req.question)

    # Route through agent (smart routing) or plain RAG
    try:
        if req.use_agent:
            generator, sources, tool_used = agentic_query(
                req.question, department=req.department, history=history
            )
        else:
            generator, sources = rag_query(
                req.question, user_id=user['id'],
                department=req.department, history=history,
            )
            tool_used = 'rag'
    except Exception:
        generator, sources = rag_query(
            req.question, user_id=user['id'],
            department=req.department, history=history,
        )
        tool_used = 'rag_fallback'

    doc_ids = [s['doc_id'] for s in sources]
    log_query(user['id'], req.question, doc_ids)

    import threading, queue as _queue
    def stream():
        yield json.dumps({'sources': sources, 'tool': tool_used}) + '\n'

        # Run Ollama in a background thread; send keepalive newlines every 3s
        # so the browser never sees a stalled connection and drops it.
        q = _queue.Queue()
        def _run():
            try:
                for tok in generator:
                    q.put(tok)
            except Exception as e:
                q.put(f'\n\n[Error: {e}]')
            finally:
                q.put(None)

        threading.Thread(target=_run, daemon=True).start()

        full_answer = []
        while True:
            try:
                tok = q.get(timeout=3)
            except _queue.Empty:
                yield ' '   # keepalive — frontend trims whitespace-only tokens
                continue
            if tok is None:
                break
            full_answer.append(tok)
            yield tok

        if req.session_id:
            answer_text = ''.join(full_answer)
            save_message(req.session_id, user['id'], 'assistant', answer_text)

    return StreamingResponse(stream(), media_type='text/event-stream')

# ── History ───────────────────────────────────────────────────────────────────
@app.get('/history')
async def history(user=Depends(get_current_user)):
    return get_history(user['id'], role=user['role'])

@app.get('/session/{session_id}')
async def session_history(session_id: str, user=Depends(get_current_user)):
    return get_session_history(session_id, limit=20)

# ── Stats ─────────────────────────────────────────────────────────────────────
@app.get('/stats')
async def stats(user=Depends(get_current_user)):
    db_stats = get_stats()
    try:
        es_health = _req.get(f'{ES_URL}/_cluster/health', timeout=3).json()
        es_count  = _req.get(f'{ES_URL}/{INDEX}/_count', timeout=3).json().get('count', 0)
        es_status = 'healthy'
    except Exception:
        es_health, es_count, es_status = {}, 0, 'unreachable'

    try:
        models = _req.get(f'{OLLAMA_URL}/api/tags', timeout=3).json().get('models', [])
        ollama_status = 'healthy'
        ollama_models = [m['name'] for m in models]
    except Exception:
        ollama_status, ollama_models = 'unreachable', []

    db_host = os.getenv('DATABRICKS_HOST', '')

    # S3 status
    s3 = reload_s3_from_settings()
    s3_status_val = 'configured' if s3.configured else 'not_configured'

    return {
        **db_stats,
        'docs_indexed': es_count,
        'services': {
            'elasticsearch': es_status,            's3': s3_status_val,
            'ollama': ollama_status,
            'postgres': 'healthy',
            'databricks': 'configured' if (db_host and 'your-workspace' not in db_host) else 'demo_mode',
        },
        'ollama_models': ollama_models,
        'es_cluster_status': es_health.get('status', 'unknown'),
    }

@app.get('/stats/daily')
async def daily_stats(days: int = 7, user=Depends(get_current_user)):
    return {'days': days, 'data': get_daily_stats(days)}

# ── Upload documents ──────────────────────────────────────────────────────────
def _chunk_text(text: str, size: int = 400) -> list[str]:
    words = text.split()
    return [' '.join(words[i:i+size]) for i in range(0, len(words), size) if words[i:i+size]]

def _embed(text: str) -> list:
    r = _req.post(f'{OLLAMA_URL}/api/embeddings',
        json={'model': 'nomic-embed-text', 'prompt': text}, timeout=60)
    return r.json()['embedding']

def _es(method, path, body=None):
    r = _req.request(method, f'{ES_URL}/{path}',
        json=body, headers={'Content-Type': 'application/json'}, timeout=30)
    return r.json()

def _ensure_index():
    r = _req.get(f'{ES_URL}/{INDEX}', timeout=5)
    if r.status_code == 404:
        # number_of_replicas: 0 — single-node deployment; a replica can never be
        # assigned to the same node as its primary, so requesting one just leaves
        # the cluster permanently (and misleadingly) "yellow". Raise this once a
        # real multi-node cluster exists.
        _es('PUT', INDEX, {'settings': {'number_of_shards': 2, 'number_of_replicas': 0},
            'mappings': {'properties': {
                'content':    {'type': 'text'},
                'vector':     {'type': 'dense_vector', 'dims': 768, 'index': True, 'similarity': 'cosine'},
                'doc_id':     {'type': 'keyword'},
                'department': {'type': 'keyword'},
                'doc_type':   {'type': 'keyword'},
                'chunk_index':{'type': 'integer'},
            }}})

@app.post('/upload')
async def upload(
    file: UploadFile = File(...),
    department: str = Form('general'),
    doc_type: str = Form('policy'),
    user=Depends(require_admin_or_manager),
):
    data = await file.read()
    filename = file.filename or 'document'

    # Extract text
    if filename.lower().endswith('.pdf'):
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            text = '\n'.join(p.extract_text() or '' for p in reader.pages)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f'PDF parse error: {e}')
    else:
        text = data.decode('utf-8', errors='ignore')

    if not text.strip():
        raise HTTPException(status_code=400, detail='No text found in document')

    chunks = _chunk_text(text)
    _ensure_index()

    doc_id_base = filename.replace(' ', '_').replace('.', '_')
    indexed = 0
    for i, chunk in enumerate(chunks):
        vector = _embed(chunk)
        _es('POST', f'{INDEX}/_doc', {
            'content': chunk, 'vector': vector,
            'doc_id': f'{doc_id_base}_chunk{i}',
            'department': department, 'doc_type': doc_type,
            'chunk_index': i,
        })
        indexed += 1

    return {'status': 'success', 'filename': filename, 'chunks_indexed': indexed}

# ── User management (admin only) ──────────────────────────────────────────────
class CreateUserRequest(BaseModel):
    email: str
    password: str
    role: str

class UpdateRoleRequest(BaseModel):
    role: str

@app.get('/users')
async def list_users(user=Depends(require_admin)):
    return get_users()

@app.post('/users')
async def add_user(req: CreateUserRequest, user=Depends(require_admin)):
    ok = create_user(req.email, req.password, req.role)
    if not ok:
        raise HTTPException(status_code=400, detail='Email already exists')
    return {'status': 'created'}

@app.delete('/users/{user_id}')
async def remove_user(user_id: int, user=Depends(require_admin)):
    if user_id == user['id']:
        raise HTTPException(status_code=400, detail='Cannot delete yourself')
    delete_user(user_id)
    return {'status': 'deleted'}

@app.patch('/users/{user_id}')
async def change_role(user_id: int, req: UpdateRoleRequest, user=Depends(require_admin)):
    update_user_role(user_id, req.role)
    return {'status': 'updated'}

# ── Settings (admin only) ─────────────────────────────────────────────────────
@app.get('/settings')
async def read_settings(user=Depends(require_admin)):
    return get_settings()

@app.post('/settings')
async def write_settings(data: dict, user=Depends(require_admin)):
    save_settings(data)
    return {'status': 'saved'}

# ── Public branding (no auth — used by frontend on load) ─────────────────────
@app.get('/branding')
async def branding():
    s = get_settings()
    return {
        'company_name': s.get('company_name', 'EnterpriseIQ'),
        'logo_url':     s.get('logo_url', ''),
        'primary_color':s.get('primary_color', '#2563eb'),
        'tagline':      s.get('tagline', 'Enterprise AI Platform'),
    }

# ── Databricks Sync ───────────────────────────────────────────────────────────
@app.post('/sync')
async def sync(user=Depends(require_admin_or_manager)):
    try:
        # Read from Settings DB first, fall back to .env
        s        = get_settings()
        db_host  = s.get('databricks_host') or os.getenv('DATABRICKS_HOST', '')
        db_token = s.get('databricks_token') or os.getenv('DATABRICKS_TOKEN', '')
        db_table = s.get('databricks_table') or 'promptiq.documents'
        headers  = {'Authorization': f'Bearer {db_token}', 'Content-Type': 'application/json'}

        wh = _req.get(f'{db_host}/api/2.0/sql/warehouses', headers=headers, timeout=15).json()
        warehouses = wh.get('warehouses', [])
        wh_id = next((w['id'] for w in warehouses if w.get('state') == 'RUNNING'), warehouses[0]['id'])

        r = _req.post(f'{db_host}/api/2.0/sql/statements', headers=headers, json={
            'warehouse_id': wh_id,
            'statement': f'SELECT id, content, department, doc_type FROM {db_table}',
            'wait_timeout': '50s'
        }).json()

        sid   = r.get('statement_id')
        state = r.get('status', {}).get('state', '')
        for _ in range(40):
            if state in ('SUCCEEDED', 'FAILED', 'CANCELED', 'CLOSED'): break
            _time.sleep(3)
            r     = _req.get(f'{db_host}/api/2.0/sql/statements/{sid}', headers=headers).json()
            state = r.get('status', {}).get('state', '')

        if state != 'SUCCEEDED':
            raise Exception(f'Databricks query failed: {state}')

        docs = [{'id': row[0], 'content': row[1], 'department': row[2], 'doc_type': row[3]}
                for row in r.get('result', {}).get('data_array', [])]

        # Delete only Databricks records — preserve policy docs (POL-*)
        _ensure_index()
        _es('POST', f'{INDEX}/_delete_by_query', {
            'query': {
                'bool': {
                    'must_not': [
                        {'prefix': {'doc_id': 'POL-'}},
                        {'term':   {'doc_type': 'policy'}},
                    ]
                }
            }
        })

        total = 0
        for doc in docs:
            vector = _embed(doc['content'])
            _es('POST', f'{INDEX}/_doc', {
                'content': doc['content'], 'vector': vector,
                'doc_id': doc['id'], 'department': doc['department'],
                'doc_type': doc['doc_type'], 'chunk_index': 0,
            })
            total += 1

        count = _es('GET', f'{INDEX}/_count').get('count', total)
        return {'status': 'success', 'docs_synced': total, 'chunks_indexed': count}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── S3 Connector Endpoints ───────────────────────────────────────────────────

class S3ConfigRequest(BaseModel):
    s3_bucket: str
    s3_region: str = 'ap-south-1'
    s3_prefix: str = ''
    s3_access_key: str = ''
    s3_secret_key: str = ''
    s3_endpoint_url: str = ''    # For MinIO/Ceph


@app.get('/s3/status')
async def s3_status(user=Depends(require_admin)):
    """Test S3 connection and show bucket summary."""
    s3 = reload_s3_from_settings()
    return s3.test_connection()


@app.get('/s3/files')
async def s3_files(
    prefix: str = None,
    file_type: str = None,
    user=Depends(require_admin),
):
    """List files in the configured S3 bucket."""
    s3 = reload_s3_from_settings()
    if not s3.configured:
        return {'error': 'S3 not configured', 'files': [], 'count': 0}
    types = [file_type] if file_type else None
    try:
        files = s3.list_objects(prefix=prefix, file_types=types)
        return {
            'files': files,
            'count': len(files),
            'bucket': s3.bucket,
            'prefix': s3.prefix or '(root)',
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/s3/sync')
async def s3_sync(incremental: bool = True, user=Depends(require_admin_or_manager)):
    """
    Sync documents from S3 into the knowledge base.
    Set incremental=false for a full re-sync.
    """
    s3 = reload_s3_from_settings()
    if not s3.configured:
        raise HTTPException(status_code=400, detail='S3 not configured — set bucket in Settings')
    try:
        result = s3.sync_to_index(incremental=incremental)
        if result.get('status') == 'error':
            raise HTTPException(status_code=500, detail=result.get('error', 'Sync failed'))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete('/s3/documents')
async def s3_delete_indexed(user=Depends(require_admin)):
    """Delete all S3-sourced documents from the Elasticsearch index."""
    s3 = reload_s3_from_settings()
    return s3.delete_indexed_documents()


@app.post('/s3/config')
async def s3_save_config(req: S3ConfigRequest, user=Depends(require_admin)):
    """
    Save S3 configuration to the settings table.
    This persists the config so it survives server restarts.
    """
    settings = get_settings()
    settings['s3_bucket'] = req.s3_bucket
    settings['s3_region'] = req.s3_region
    settings['s3_prefix'] = req.s3_prefix
    settings['s3_access_key'] = req.s3_access_key
    settings['s3_secret_key'] = req.s3_secret_key
    settings['s3_endpoint_url'] = req.s3_endpoint_url
    save_settings(settings)

    # Reload connector with new config
    s3 = reload_s3_from_settings()
    test_result = s3.test_connection()

    return {
        'status': 'saved',
        'connection_test': test_result,
    }


@app.get('/s3/config')
async def s3_get_config(user=Depends(require_admin)):
    """Get current S3 configuration (keys masked)."""
    settings = get_settings()
    return {
        's3_bucket': settings.get('s3_bucket', ''),
        's3_region': settings.get('s3_region', 'ap-south-1'),
        's3_prefix': settings.get('s3_prefix', ''),
        's3_access_key': '***' + settings.get('s3_access_key', '')[-4:] if settings.get('s3_access_key') else '',
        's3_secret_key': '***' if settings.get('s3_secret_key') else '',
        's3_endpoint_url': settings.get('s3_endpoint_url', ''),
    }

# ── Generic Database Connector Endpoints ─────────────────────────────────────

class DBSourceCreateRequest(BaseModel):
    name: str                              # unique label, e.g. "policy_db"
    db_type: str = ''                      # postgresql/mysql/mssql/oracle/sqlite
    host: str = ''
    port: int = 0
    database: str = ''
    username: str = ''
    password: str = ''
    extra_params: str = ''
    connection_string: str = ''            # raw SQLAlchemy URL (overrides above)
    query: str                             # SELECT statement
    column_map: Optional[Dict] = None      # {"id":"doc_id", "content":"body"}
    description: str = ''

class DBSourceUpdateRequest(BaseModel):
    db_type: str = ''
    host: str = ''
    port: int = 0
    database: str = ''
    username: str = ''
    password: str = ''
    extra_params: str = ''
    connection_string: str = ''
    query: str = ''
    column_map: Optional[Dict] = None
    description: str = ''


@app.get('/db-sources/types')
async def db_source_types(user=Depends(require_admin)):
    """List supported database types with default ports."""
    return {
        'types': [
            {'key': k, 'label': v['label'], 'default_port': v['port']}
            for k, v in DB_TYPES.items()
        ],
    }


@app.get('/db-sources')
async def list_db_sources(user=Depends(require_admin)):
    """List all configured database sources (connection strings masked)."""
    db = get_generic_db()
    return {'sources': db.list_sources(), 'count': len(db.sources)}


@app.post('/db-sources')
async def add_db_source(req: DBSourceCreateRequest, user=Depends(require_admin)):
    """
    Register a new database source.
    Pass either discrete fields (db_type/host/port/etc.) or a raw connection_string.
    Discrete fields take priority — the frontend constructs the connection string for the user.
    """
    # Build connection string from discrete fields or use raw
    if req.db_type and req.host and req.database:
        try:
            conn_str = build_connection_string(
                db_type=req.db_type,
                host=req.host,
                port=req.port or DB_TYPES.get(req.db_type, {}).get('port', 5432),
                database=req.database,
                username=req.username,
                password=req.password,
                extra_params=req.extra_params,
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    elif req.connection_string:
        conn_str = req.connection_string
    else:
        raise HTTPException(
            status_code=400,
            detail='Provide either (db_type + host + database) or a raw connection_string',
        )

    db = get_generic_db()
    result = db.add_source(
        name=req.name,
        connection_string=conn_str,
        query=req.query,
        column_map=req.column_map,
        description=req.description,
    )
    if result.get('status') == 'error':
        raise HTTPException(status_code=400, detail=result['error'])
    return result


@app.put('/db-sources/{name}')
async def update_db_source(name: str, req: DBSourceUpdateRequest, user=Depends(require_admin)):
    """Update an existing database source."""
    db = get_generic_db()

    conn_str = None
    if req.db_type and req.host and req.database:
        conn_str = build_connection_string(
            db_type=req.db_type, host=req.host,
            port=req.port or DB_TYPES.get(req.db_type, {}).get('port', 5432),
            database=req.database, username=req.username,
            password=req.password, extra_params=req.extra_params,
        )
    elif req.connection_string:
        conn_str = req.connection_string

    result = db.update_source(
        name=name,
        connection_string=conn_str,
        query=req.query or None,
        column_map=req.column_map,
        description=req.description if req.description else None,
    )
    if result.get('status') == 'error':
        raise HTTPException(status_code=400, detail=result['error'])
    return result


@app.delete('/db-sources/{name}')
async def remove_db_source(name: str, user=Depends(require_admin)):
    """Remove a database source and close its connections."""
    db = get_generic_db()
    result = db.remove_source(name)
    if result.get('status') == 'error':
        raise HTTPException(status_code=404, detail=result['error'])
    return result


@app.post('/db-sources/{name}/test')
async def test_db_source(name: str, user=Depends(require_admin)):
    """Test connection and preview first 5 rows from the configured query."""
    db = get_generic_db()
    source = db.get_source(name)
    if not source:
        raise HTTPException(status_code=404, detail=f'Source "{name}" not found')
    return source.test_connection()


@app.post('/db-sources/{name}/sync')
async def sync_db_source(name: str, incremental: bool = True, user=Depends(require_admin_or_manager)):
    """Sync documents from a database source into the knowledge base."""
    db = get_generic_db()
    source = db.get_source(name)
    if not source:
        raise HTTPException(status_code=404, detail=f'Source "{name}" not found')
    result = source.sync_to_index(incremental=incremental)
    if result.get('status') == 'error':
        raise HTTPException(status_code=500, detail=result.get('error', 'Sync failed'))
    return result


@app.delete('/db-sources/{name}/documents')
async def delete_db_source_documents(name: str, user=Depends(require_admin)):
    """Delete all documents from this source from the Elasticsearch index."""
    db = get_generic_db()
    source = db.get_source(name)
    if not source:
        raise HTTPException(status_code=404, detail=f'Source "{name}" not found')
    return source.delete_indexed_documents()


# ── Jira Endpoints ────────────────────────────────────────────────────────────
@app.get('/jira/issues')
async def jira_issues(
    project: str = None,
    status:  str = None,
    days:    int = 7,
    user=Depends(get_current_user)
):
    """Fetch Jira issues with optional filters."""
    try:
        jira = get_jira()
        if not jira.host:
            return {'demo': True, 'issues': [], 'message': 'Jira not configured — set JIRA_HOST, JIRA_EMAIL, JIRA_TOKEN in Settings'}
        issues = jira.get_issues(project=project, status=status, days=days)
        return {'demo': False, 'issues': issues, 'count': len(issues)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/jira/sprint')
async def jira_sprint(board_id: str, user=Depends(get_current_user)):
    """Get current sprint summary for a board."""
    try:
        jira = get_jira()
        if not jira.host:
            return {'demo': True, 'sprint': {}, 'message': 'Jira not configured'}
        return {'demo': False, 'sprint': jira.get_sprint_summary(board_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/jira/stuck')
async def jira_stuck(project: str = None, days_idle: int = 5, user=Depends(get_current_user)):
    """Get issues stuck in progress for N+ days."""
    try:
        jira = get_jira()
        if not jira.host:
            # Return demo stuck issues
            demo = [
                # No stuck issues left, all done!
            ]
            return {'demo': True, 'issues': demo, 'count': len(demo)}
        issues = jira.get_stuck_issues(project=project, days_idle=days_idle)
        return {'demo': False, 'issues': issues, 'count': len(issues)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/jira/completed')
async def jira_completed(project: str = None, user=Depends(get_current_user)):
    """Issues completed this week."""
    try:
        jira = get_jira()
        if not jira.host:
            demo = [
                {'key': 'PROJ-101', 'summary': 'Payment gateway integration',      'assignee': 'Rahul S',  'status': 'Done', 'updated': '2026-05-14'},
                {'key': 'PROJ-87',  'summary': 'AML report generation fix',        'assignee': 'Priya K',  'status': 'Done', 'updated': '2026-05-14'},
                {'key': 'PROJ-94',  'summary': 'User role migration script',       'assignee': 'Amit V',   'status': 'Done', 'updated': '2026-05-13'},
                {'key': 'PROJ-78',  'summary': 'Dashboard stats API',              'assignee': 'Deepa R',  'status': 'Done', 'updated': '2026-05-12'},
                {'key': 'PROJ-82',  'summary': 'Role-based audit log filter',      'assignee': 'Suresh V', 'status': 'Done', 'updated': '2026-05-11'},
                {'key': 'PROJ-85',  'summary': 'PDF upload + Elasticsearch index', 'assignee': 'Ananya K', 'status': 'Done', 'updated': '2026-05-11'},
                {'key': 'PROJ-90',  'summary': 'Llama3 + RAG pipeline tuning',    'assignee': 'Rahul S',  'status': 'Done', 'updated': '2026-05-10'},
                {'key': 'PROJ-96',  'summary': 'Insights analytics page',          'assignee': 'Deepa R',  'status': 'Done', 'updated': '2026-05-15'},
                {'key': 'PROJ-99',  'summary': 'Jira & HRMS connector layer',      'assignee': 'Priya K',  'status': 'Done', 'updated': '2026-05-15'},
            ]
            return {'demo': True, 'issues': demo, 'count': len(demo)}
        issues = jira.get_completed_this_week(project=project)
        return {'demo': False, 'issues': issues, 'count': len(issues)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── HRMS Endpoints ────────────────────────────────────────────────────────────
@app.get('/hrms/leave')
async def hrms_leave(
    min_days:   int = 10,
    department: str = None,
    user=Depends(get_current_user)
):
    """Employees with leave >= min_days."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Manager or admin role required')
    try:
        hrms = get_hrms()
        if not hrms.host:
            data = [
                r for r in DEMO_LEAVE_DATA
                if r['total_days'] >= min_days and
                   (not department or r['department'].lower() == department.lower())
            ]
            return {'demo': True, 'employees': data, 'count': len(data),
                    'summary': f'{len(data)} employees with {min_days}+ days leave'}
        records = hrms.get_leave_report(min_days=min_days, department=department)
        return {'demo': False, 'employees': records, 'count': len(records)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/hrms/headcount')
async def hrms_headcount(user=Depends(get_current_user)):
    """Headcount by department."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Manager or admin role required')
    try:
        hrms = get_hrms()
        if not hrms.host:
            return {'demo': True, 'headcount': DEMO_HEADCOUNT,
                    'total': sum(DEMO_HEADCOUNT.values())}
        data = hrms.get_headcount()
        return {'demo': False, 'headcount': data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/hrms/attrition')
async def hrms_attrition(months: int = 3, user=Depends(get_current_user)):
    """Attrition data for last N months."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Manager or admin role required')
    try:
        hrms = get_hrms()
        if not hrms.host:
            return {'demo': True, 'attrition_rate': '4.2%', 'resigned': 14,
                    'months': months, 'message': 'Demo data — connect HRMS for live data'}
        data = hrms.get_attrition(months=months)
        return {'demo': False, 'data': data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
