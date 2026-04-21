import os, io, json, time as _time
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from jose import jwt, JWTError
from datetime import datetime, timedelta
import requests as _req

from db.audit import (
    log_query, get_history, get_stats, init_db,
    verify_login, get_users, create_user, delete_user, update_user_role,
    get_settings, save_settings,
)
from rag.pipeline import rag_query

SECRET_KEY   = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM    = os.getenv('JWT_ALGORITHM', 'HS256')
EXPIRE_HOURS = int(os.getenv('JWT_EXPIRE_HOURS', '8'))
ES_URL       = os.getenv('ELASTIC_URL', 'http://elasticsearch:9200')
OLLAMA_URL   = os.getenv('OLLAMA_URL',  'http://ollama:11434')
INDEX        = 'promptiq_docs'

app = FastAPI(title='PromptIQ API', version='1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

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
    question: str
    department: str = None

@app.post('/query')
async def query(req: QueryRequest, user=Depends(get_current_user)):
    generator, sources = rag_query(req.question, user_id=user['id'], department=req.department)
    doc_ids = [s['doc_id'] for s in sources]
    log_query(user['id'], req.question, doc_ids)

    def stream():
        yield json.dumps({'sources': sources}) + '\n'
        for token in generator:
            yield token

    return StreamingResponse(stream(), media_type='text/event-stream')

# ── History ───────────────────────────────────────────────────────────────────
@app.get('/history')
async def history(user=Depends(get_current_user)):
    return get_history(user['id'], role=user['role'])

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
    return {
        **db_stats,
        'docs_indexed': es_count,
        'services': {
            'elasticsearch': es_status,
            'ollama': ollama_status,
            'postgres': 'healthy',
            'databricks': 'configured' if (db_host and 'your-workspace' not in db_host) else 'demo_mode',
        },
        'ollama_models': ollama_models,
        'es_cluster_status': es_health.get('status', 'unknown'),
    }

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
        _es('PUT', INDEX, {'settings': {'number_of_shards': 2, 'number_of_replicas': 1},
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
        'company_name': s.get('company_name', 'PromptIQ'),
        'logo_url':     s.get('logo_url', ''),
        'primary_color':s.get('primary_color', '#2563eb'),
        'tagline':      s.get('tagline', 'Enterprise AI Platform'),
    }

# ── Databricks Sync ───────────────────────────────────────────────────────────
@app.post('/sync')
async def sync(user=Depends(require_admin_or_manager)):
    try:
        db_host  = os.getenv('DATABRICKS_HOST', '')
        db_token = os.getenv('DATABRICKS_TOKEN', '')
        headers  = {'Authorization': f'Bearer {db_token}', 'Content-Type': 'application/json'}

        wh = _req.get(f'{db_host}/api/2.0/sql/warehouses', headers=headers, timeout=15).json()
        warehouses = wh.get('warehouses', [])
        wh_id = next((w['id'] for w in warehouses if w.get('state') == 'RUNNING'), warehouses[0]['id'])

        r = _req.post(f'{db_host}/api/2.0/sql/statements', headers=headers, json={
            'warehouse_id': wh_id,
            'statement': 'SELECT id, content, department, doc_type FROM promptiq.documents',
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

        # Recreate index
        _req.delete(f'{ES_URL}/{INDEX}', timeout=10)
        _ensure_index()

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
