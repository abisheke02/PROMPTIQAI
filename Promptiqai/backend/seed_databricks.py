"""
seed_databricks.py
──────────────────
Reads the 6 detail text files from sample_documents/ and inserts them as
rows into the Databricks SQL table `promptiq.documents`.

Usage (from the backend/ directory):
    python seed_databricks.py

Environment variables (loaded from ../.env automatically):
    DATABRICKS_HOST   e.g. https://dbc-xxxxx.cloud.databricks.com
    DATABRICKS_TOKEN  dapi…

Table schema expected:
    promptiq.documents (
        id         STRING,
        content    STRING,
        department STRING,
        doc_type   STRING
    )
"""

import os, sys, time, pathlib, textwrap, requests
from dotenv import load_dotenv

# ── Load .env from project root ───────────────────────────────────────────────
ROOT = pathlib.Path(__file__).parent.parent
load_dotenv(ROOT / '.env')

DB_HOST  = os.getenv('DATABRICKS_HOST', '').rstrip('/')
DB_TOKEN = os.getenv('DATABRICKS_TOKEN', '')
DB_TABLE = os.getenv('DATABRICKS_TABLE', 'promptiq.documents')
DOCS_DIR = ROOT / 'sample_documents'

if not DB_HOST or not DB_TOKEN:
    sys.exit('[seed] ERROR: DATABRICKS_HOST and DATABRICKS_TOKEN must be set in .env')

HEADERS = {
    'Authorization': f'Bearer {DB_TOKEN}',
    'Content-Type':  'application/json',
}

# ── Document metadata: filename → (id, department, doc_type) ─────────────────
DOC_META = {
    'Finance_Expense_Policy.txt':     ('DET-001', 'finance',    'policy'),
    'HR_Leave_Policy.txt':            ('DET-002', 'hr',         'policy'),
    'IT_Security_Policy.txt':         ('DET-003', 'it',         'policy'),
    'Legal_Contract_Guidelines.txt':  ('DET-004', 'legal',      'policy'),
    'Operations_SOP.txt':             ('DET-005', 'operations', 'policy'),
    'Sales_Pipeline_Procedure.txt':   ('DET-006', 'sales',      'policy'),
}

# ── Helpers ───────────────────────────────────────────────────────────────────

def _start_warehouse(wh_id: str):
    """Start a warehouse and wait until it reaches RUNNING state (up to 3 min)."""
    print(f'[seed] Starting warehouse {wh_id} ...')
    requests.post(f'{DB_HOST}/api/2.0/sql/warehouses/{wh_id}/start',
                  headers=HEADERS, timeout=30)
    for _ in range(36):          # poll up to 3 minutes
        time.sleep(5)
        resp = requests.get(f'{DB_HOST}/api/2.0/sql/warehouses/{wh_id}',
                            headers=HEADERS, timeout=15)
        resp.raise_for_status()
        state = resp.json().get('state', '')
        print(f'[seed]   ... warehouse state: {state}')
        if state == 'RUNNING':
            # Extra warm-up grace period for Serverless warehouses
            print('[seed]   ... waiting 10 s for warehouse to fully warm up ...')
            time.sleep(10)
            return
    sys.exit('[seed] ERROR: Warehouse did not reach RUNNING state in time.')


def _get_warehouse_id() -> str:
    """Return the first suitable warehouse id, starting it if STOPPED."""
    resp = requests.get(f'{DB_HOST}/api/2.0/sql/warehouses', headers=HEADERS, timeout=15)
    resp.raise_for_status()
    warehouses = resp.json().get('warehouses', [])
    if not warehouses:
        sys.exit('[seed] ERROR: No SQL warehouses found in your Databricks workspace.')
    running = [w for w in warehouses if w.get('state') == 'RUNNING']
    wh = running[0] if running else warehouses[0]
    print(f'[seed] Using warehouse: {wh.get("name")} ({wh["id"]}) - state: {wh.get("state")}')
    if wh.get('state') != 'RUNNING':
        _start_warehouse(wh['id'])
    return wh['id']


def _exec_sql(wh_id: str, statement: str, wait: int = 50) -> dict:
    """Submit a SQL statement and poll until it finishes. Retries on transient 400s."""
    for attempt in range(1, 6):
        resp = requests.post(
            f'{DB_HOST}/api/2.0/sql/statements',
            headers=HEADERS,
            json={'warehouse_id': wh_id, 'statement': statement, 'wait_timeout': f'{wait}s'},
            timeout=90,
        )
        if resp.status_code == 400 and attempt < 5:
            print(f'[seed]   ... 400 received (attempt {attempt}/5), retrying in 5 s ...')
            time.sleep(5)
            continue
        resp.raise_for_status()
        break

    result = resp.json()
    sid    = result.get('statement_id')
    state  = result.get('status', {}).get('state', '')

    # Poll if not yet complete
    for _ in range(40):
        if state in ('SUCCEEDED', 'FAILED', 'CANCELED', 'CLOSED'):
            break
        time.sleep(3)
        poll = requests.get(
            f'{DB_HOST}/api/2.0/sql/statements/{sid}',
            headers=HEADERS, timeout=30,
        )
        poll.raise_for_status()
        result = poll.json()
        state  = result.get('status', {}).get('state', '')

    return result


def _escape(s: str) -> str:
    """Escape a string for safe embedding inside single-quoted SQL literals."""
    return s.replace("\\", "\\\\").replace("'", "\\'")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    wh_id = _get_warehouse_id()

    # Ensure the schema and table exist
    print(f'[seed] Ensuring schema and table {DB_TABLE} exist ...')
    schema = DB_TABLE.split('.')[0] if '.' in DB_TABLE else 'promptiq'
    _exec_sql(wh_id, f'CREATE SCHEMA IF NOT EXISTS {schema}')
    _exec_sql(wh_id, textwrap.dedent(f"""
        CREATE TABLE IF NOT EXISTS {DB_TABLE} (
            id         STRING NOT NULL,
            content    STRING,
            department STRING,
            doc_type   STRING
        )
    """).strip())

    inserted = 0
    skipped  = 0

    for filename, (doc_id, department, doc_type) in DOC_META.items():
        filepath = DOCS_DIR / filename
        if not filepath.exists():
            print(f'[seed] WARNING: {filename} not found — skipping.')
            skipped += 1
            continue

        content = filepath.read_text(encoding='utf-8', errors='ignore')

        # Check if row already exists (idempotent)
        check = _exec_sql(
            wh_id,
            f"SELECT COUNT(*) FROM {DB_TABLE} WHERE id = '{doc_id}'"
        )
        state = check.get('status', {}).get('state', '')
        if state != 'SUCCEEDED':
            print(f'[seed] ERROR checking {doc_id}: {check}')
            continue

        rows = check.get('result', {}).get('data_array', [])
        count = int(rows[0][0]) if rows else 0

        if count > 0:
            print(f'[seed] {doc_id} ({filename}) already exists — skipping.')
            skipped += 1
            continue

        # Insert the document
        safe_content    = _escape(content)
        safe_department = _escape(department)
        safe_doc_type   = _escape(doc_type)

        insert_sql = (
            f"INSERT INTO {DB_TABLE} (id, content, department, doc_type) "
            f"VALUES ('{doc_id}', '{safe_content}', '{safe_department}', '{safe_doc_type}')"
        )

        result = _exec_sql(wh_id, insert_sql)
        state  = result.get('status', {}).get('state', '')

        if state == 'SUCCEEDED':
            print(f'[seed] OK Inserted {doc_id} - {filename} ({department})')
            inserted += 1
        else:
            err = result.get('status', {}).get('error', {})
            print(f'[seed] FAIL Failed to insert {doc_id}: {err.get("message", state)}')

    print(f'\n[seed] Done. Inserted: {inserted} | Skipped/existing: {skipped}')
    print(f'[seed] Table: {DB_TABLE} on {DB_HOST}')


if __name__ == '__main__':
    main()
