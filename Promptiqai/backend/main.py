import os
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from jose import jwt, JWTError
from datetime import datetime, timedelta
import json

from db.audit import log_query, get_history, get_stats, init_db
from rag.pipeline import rag_query

# ── Config ────────────────────────────────────────────────
SECRET_KEY = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
EXPIRE_HOURS = int(os.getenv('JWT_EXPIRE_HOURS', '8'))

# ── App ───────────────────────────────────────────────────
app = FastAPI(title='PromptIQ API', version='1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000', 'http://localhost:5173'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# ── Demo users (replace with DB lookup in production) ─────
DEMO_USERS = [
    {'id': 1, 'email': 'analyst@demo.com',  'password': 'demo123', 'role': 'analyst'},
    {'id': 2, 'email': 'manager@demo.com',  'password': 'demo123', 'role': 'manager'},
    {'id': 3, 'email': 'admin@demo.com',    'password': 'demo123', 'role': 'admin'},
]

# ── JWT helpers ───────────────────────────────────────────
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')

def create_token(user_id: int, email: str, role: str) -> str:
    payload = {
        'sub': str(user_id),
        'email': email,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=EXPIRE_HOURS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {
            'id': int(payload['sub']),
            'email': payload['email'],
            'role': payload['role'],
        }
    except JWTError:
        raise HTTPException(status_code=401, detail='Invalid or expired token')

# ── Startup ───────────────────────────────────────────────
@app.on_event('startup')
async def startup():
    init_db()

# ── Health ────────────────────────────────────────────────
@app.get('/health')
async def health():
    return {'status': 'ok', 'version': '1.0'}

# ── Auth ──────────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str

@app.post('/auth/login')
def login(req: LoginRequest):
    user = next(
        (u for u in DEMO_USERS if u['email'] == req.email and u['password'] == req.password),
        None
    )
    if not user:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    return {
        'token': create_token(user['id'], user['email'], user['role']),
        'role': user['role'],
        'email': user['email'],
    }

# ── Query ─────────────────────────────────────────────────
class QueryRequest(BaseModel):
    question: str
    department: str = None  # optional filter: retail_banking, compliance, risk_management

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

# ── History ───────────────────────────────────────────────
@app.get('/history')
async def history(user=Depends(get_current_user)):
    rows = get_history(user['id'], role=user['role'])
    return rows

# ── Databricks Sync ───────────────────────────────────────
import requests as _req
import time as _time

@app.post('/sync')
async def sync(user=Depends(get_current_user)):
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')
    try:
        es_url    = os.getenv('ELASTIC_URL', 'http://elasticsearch:9200')
        ollama_url= os.getenv('OLLAMA_URL',  'http://ollama:11434')
        db_host   = os.getenv('DATABRICKS_HOST', '')
        db_token  = os.getenv('DATABRICKS_TOKEN', '')
        index     = 'promptiq_docs'

        def embed(text):
            r = _req.post(f'{ollama_url}/api/embeddings',
                json={'model':'nomic-embed-text','prompt':text}, timeout=30)
            return r.json()['embedding']

        def es(method, path, body=None):
            r = _req.request(method, f'{es_url}/{path}',
                json=body, headers={'Content-Type':'application/json'}, timeout=30)
            return r.json()

        # 1. Fetch from Databricks
        headers = {'Authorization': f'Bearer {db_token}', 'Content-Type': 'application/json'}
        wh = _req.get(f'{db_host}/api/2.0/sql/warehouses', headers=headers, timeout=15).json()
        warehouses = wh.get('warehouses', [])
        wh_id = next((w['id'] for w in warehouses if w.get('state')=='RUNNING'), warehouses[0]['id'])

        r = _req.post(f'{db_host}/api/2.0/sql/statements', headers=headers, json={
            'warehouse_id': wh_id,
            'statement': 'SELECT id, content, department, doc_type FROM promptiq.documents',
            'wait_timeout': '50s'
        }).json()
        sid = r.get('statement_id')
        state = r.get('status',{}).get('state','')
        for _ in range(40):
            if state in ('SUCCEEDED','FAILED','CANCELED','CLOSED'): break
            _time.sleep(3)
            r = _req.get(f'{db_host}/api/2.0/sql/statements/{sid}', headers=headers).json()
            state = r.get('status',{}).get('state','')
        if state != 'SUCCEEDED':
            raise Exception(f'Databricks query failed: {state}')

        docs = [{'id':row[0],'content':row[1],'department':row[2],'doc_type':row[3]}
                for row in r.get('result',{}).get('data_array',[])]

        # 2. Recreate index
        es('DELETE', index)
        es('PUT', index, {'mappings':{'properties':{
            'content':    {'type':'text'},
            'vector':     {'type':'dense_vector','dims':768,'index':True,'similarity':'cosine'},
            'doc_id':     {'type':'keyword'},
            'department': {'type':'keyword'},
            'doc_type':   {'type':'keyword'},
            'chunk_index':{'type':'integer'},
        }}})

        # 3. Embed and index
        total = 0
        for doc in docs:
            vector = embed(doc['content'])
            es('POST', f'{index}/_doc', {
                'content': doc['content'], 'vector': vector,
                'doc_id': doc['id'], 'department': doc['department'],
                'doc_type': doc['doc_type'], 'chunk_index': 0,
            })
            total += 1

        count = es('GET', f'{index}/_count').get('count', total)
        return {'status': 'success', 'docs_synced': total, 'chunks_indexed': count}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Stats / Dashboard ─────────────────────────────────────
@app.get('/stats')
async def stats(user=Depends(get_current_user)):
    import requests as req

    db_stats = get_stats()

    # Elasticsearch health + doc count
    es_url = os.getenv('ELASTIC_URL', 'http://elasticsearch:9200')
    try:
        es_health = req.get(f'{es_url}/_cluster/health', timeout=3).json()
        es_count = req.get(f'{es_url}/promptiq_docs/_count', timeout=3).json().get('count', 0)
        es_status = 'healthy'
    except Exception:
        es_health = {}
        es_count = 0
        es_status = 'unreachable'

    # Ollama health + loaded models
    ollama_url = os.getenv('OLLAMA_URL', 'http://ollama:11434')
    try:
        models = req.get(f'{ollama_url}/api/tags', timeout=3).json().get('models', [])
        ollama_status = 'healthy'
        ollama_models = [m['name'] for m in models]
    except Exception:
        ollama_status = 'unreachable'
        ollama_models = []

    # Databricks configured?
    databricks_host = os.getenv('DATABRICKS_HOST', '')
    databricks_configured = bool(databricks_host and 'your-workspace' not in databricks_host)

    return {
        **db_stats,
        'docs_indexed': es_count,
        'services': {
            'elasticsearch': es_status,
            'ollama': ollama_status,
            'postgres': 'healthy',
            'databricks': 'configured' if databricks_configured else 'demo_mode',
        },
        'ollama_models': ollama_models,
        'es_cluster_status': es_health.get('status', 'unknown'),
    }
