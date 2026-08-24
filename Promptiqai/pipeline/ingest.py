"""
EnterpriseIQ — Data Ingestion Pipeline

Reads documents from Databricks (or local demo JSON fallback),
chunks them, embeds with nomic-embed-text via Ollama,
and indexes into Elasticsearch.

Usage:
    # With real Databricks (set DATABRICKS_HOST + DATABRICKS_TOKEN in .env):
    python pipeline/ingest.py

    # With local demo data (no Databricks needed):
    python pipeline/ingest.py --demo
"""

import os
import json
import argparse
import requests
from pathlib import Path
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv(Path(__file__).parent.parent / '.env')

ELASTIC_URL = os.getenv('ELASTIC_URL', 'http://localhost:9200')
OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://localhost:11434')
DATABRICKS_HOST = os.getenv('DATABRICKS_HOST', '')
DATABRICKS_TOKEN = os.getenv('DATABRICKS_TOKEN', '')
INDEX_NAME = 'promptiq_docs'
DEMO_DATA_PATH = Path(__file__).parent / 'demo_data.json'


def embed(text: str) -> list:
    """Embed text using Ollama nomic-embed-text (768 dims, no PyTorch needed)."""
    response = requests.post(
        f'{OLLAMA_URL}/api/embeddings',
        json={'model': 'nomic-embed-text', 'prompt': text},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()['embedding']


def es_request(method: str, path: str, body=None):
    """Direct REST call to Elasticsearch — avoids Python client version issues."""
    url = f'{ELASTIC_URL}/{path}'
    headers = {'Content-Type': 'application/json'}
    resp = requests.request(method, url, json=body, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json() if resp.content else {}


def ensure_index():
    """Create Elasticsearch index with vector mapping if it doesn't exist."""
    resp = requests.get(f'{ELASTIC_URL}/{INDEX_NAME}')
    if resp.status_code == 200:
        print(f'[ingest] Index "{INDEX_NAME}" already exists — skipping creation.')
        return

    es_request('PUT', INDEX_NAME, {
        'mappings': {
            'properties': {
                'content':     {'type': 'text'},
                'vector':      {'type': 'dense_vector', 'dims': 768, 'index': True, 'similarity': 'cosine'},
                'doc_id':      {'type': 'keyword'},
                'department':  {'type': 'keyword'},
                'doc_type':    {'type': 'keyword'},
                'chunk_index': {'type': 'integer'},
            }
        }
    })
    print(f'[ingest] Index "{INDEX_NAME}" created.')


def fetch_from_databricks() -> list:
    """Fetch documents from Databricks Delta table via REST API (no SDK needed)."""
    import time
    print(f'[ingest] Connecting to Databricks: {DATABRICKS_HOST}')
    headers = {'Authorization': f'Bearer {DATABRICKS_TOKEN}', 'Content-Type': 'application/json'}

    # Find running warehouse
    wh_resp = requests.get(f'{DATABRICKS_HOST}/api/2.0/sql/warehouses', headers=headers, timeout=15)
    wh_resp.raise_for_status()
    warehouses = wh_resp.json().get('warehouses', [])
    wh = next((w for w in warehouses if w.get('state') == 'RUNNING'), warehouses[0] if warehouses else None)
    if not wh:
        raise RuntimeError('No SQL warehouses found in Databricks.')
    wh_id = wh['id']
    print(f'[ingest] Using warehouse: {wh["name"]} ({wh_id})')

    # Execute query
    r = requests.post(f'{DATABRICKS_HOST}/api/2.0/sql/statements', headers=headers, json={
        'warehouse_id': wh_id,
        'statement': 'SELECT id, content, department, doc_type FROM promptiq.documents',
        'wait_timeout': '50s',
    }).json()
    sid = r.get('statement_id')
    state = r.get('status', {}).get('state', '')
    for _ in range(40):
        if state in ('SUCCEEDED', 'FAILED', 'CANCELED', 'CLOSED'):
            break
        time.sleep(3)
        r = requests.get(f'{DATABRICKS_HOST}/api/2.0/sql/statements/{sid}', headers=headers).json()
        state = r.get('status', {}).get('state', '')
    if state != 'SUCCEEDED':
        raise RuntimeError(f'Databricks query failed: {r.get("status", {}).get("error", state)}')

    data_array = r.get('result', {}).get('data_array', [])
    rows = []
    for row in data_array:
        rows.append({
            'id': row[0],
            'content': row[1],
            'department': row[2],
            'doc_type': row[3],
        })
    print(f'[ingest] Fetched {len(rows)} documents from Databricks.')
    return rows




def fetch_from_demo_json() -> list:
    """Load documents from local demo_data.json (no Databricks needed)."""
    if not DEMO_DATA_PATH.exists():
        raise FileNotFoundError(
            f'Demo data not found at {DEMO_DATA_PATH}. '
            'Run: python pipeline/generate_demo_data.py first.'
        )
    with open(DEMO_DATA_PATH) as f:
        data = json.load(f)
    print(f'[ingest] Loaded {len(data)} documents from demo_data.json.')
    return data


def chunk_documents(docs: list) -> list:
    """Split documents into 400-word chunks with 50-word overlap."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=50,
        separators=['\n\n', '\n', '.', ' '],
    )
    chunks = []
    for doc in docs:
        parts = splitter.split_text(doc['content'])
        for i, part in enumerate(parts):
            chunks.append({
                'chunk_text':  part,
                'doc_id':      doc['id'],
                'department':  doc.get('department', 'general'),
                'doc_type':    doc.get('doc_type', 'document'),
                'chunk_index': i,
            })
    return chunks


def embed_and_index(chunks: list):
    """Embed each chunk and index into Elasticsearch via REST."""
    print(f'[ingest] Embedding and indexing {len(chunks)} chunks...')
    total = 0

    for chunk in chunks:
        vector = embed(chunk['chunk_text'])
        es_request('POST', f'{INDEX_NAME}/_doc', {
            'content':     chunk['chunk_text'],
            'vector':      vector,
            'doc_id':      chunk['doc_id'],
            'department':  chunk['department'],
            'doc_type':    chunk['doc_type'],
            'chunk_index': chunk['chunk_index'],
        })
        total += 1
        if total % 10 == 0:
            print(f'[ingest]   indexed {total}/{len(chunks)}...', end='\r')

    print(f'\n[ingest] Done. {total} chunks indexed in Elasticsearch.')


def run(use_demo: bool = False):
    ensure_index()

    if use_demo or not (DATABRICKS_HOST and DATABRICKS_TOKEN):
        if not use_demo:
            print('[ingest] No Databricks credentials found — using demo data fallback.')
        docs = fetch_from_demo_json()
    else:
        docs = fetch_from_databricks()

    chunks = chunk_documents(docs)
    embed_and_index(chunks)

    count = es_request('GET', f'{INDEX_NAME}/_count')['count']
    print(f'[ingest] Verification: {count} total chunks in index.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--demo', action='store_true', help='Use local demo data instead of Databricks')
    args = parser.parse_args()
    run(use_demo=args.demo)
