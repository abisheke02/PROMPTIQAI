"""Upload demo_data.json to Databricks promptiq.documents table."""
import requests
import json
import time
import os

HOST  = os.getenv('DATABRICKS_HOST', 'https://dbc-90895339-f24a.cloud.databricks.com')
TOKEN = os.getenv('DATABRICKS_TOKEN')
WH    = os.getenv('DATABRICKS_WAREHOUSE_ID', '31da13c58d75ea81')
headers = {'Authorization': f'Bearer {TOKEN}', 'Content-Type': 'application/json'}

def run_sql(stmt):
    r = requests.post(f'{HOST}/api/2.0/sql/statements', headers=headers, json={
        'warehouse_id': WH, 'statement': stmt, 'wait_timeout': '50s'
    }).json()
    state = r.get('status', {}).get('state', '')
    sid = r.get('statement_id')
    for _ in range(40):
        if state in ('SUCCEEDED', 'FAILED', 'CANCELED', 'CLOSED'):
            break
        time.sleep(3)
        r = requests.get(f'{HOST}/api/2.0/sql/statements/{sid}', headers=headers).json()
        state = r.get('status', {}).get('state', '')
    if state != 'SUCCEEDED':
        err = r.get('status', {}).get('error', state)
        print(f'  FAILED: {err}')
        return False
    return True

def esc(s):
    return str(s).replace("'", "''").replace('\\', '\\\\')

with open('d:/promptiqai/Promptiqai/pipeline/demo_data.json') as f:
    docs = json.load(f)

print(f'Uploading {len(docs)} documents to Databricks...')

BATCH = 30
total = 0
failed = 0

for i in range(0, len(docs), BATCH):
    batch = docs[i:i + BATCH]
    rows = []
    for d in batch:
        rows.append(f"('{esc(d['id'])}', '{esc(d['content'])}', '{esc(d['department'])}', '{esc(d['doc_type'])}')")
    stmt = 'INSERT INTO promptiq.documents VALUES ' + ', '.join(rows)
    ok = run_sql(stmt)
    total += len(batch)
    if not ok:
        failed += len(batch)
    print(f'  {total}/{len(docs)} inserted', end='\r')

print(f'\nDone. {total - failed} succeeded, {failed} failed.')

# Verify
r = requests.post(f'{HOST}/api/2.0/sql/statements', headers=headers, json={
    'warehouse_id': WH,
    'statement': 'SELECT COUNT(*), department FROM promptiq.documents GROUP BY department',
    'wait_timeout': '50s'
}).json()
rows = r.get('result', {}).get('data_array', [])
print('\nVerification:')
for row in rows:
    print(f'  {row[1]}: {row[0]} docs')
