"""
EnterpriseIQ — Databricks Explorer

Connects to a Databricks workspace and lists available catalogs,
schemas, and tables. Use this to find where your data lives before
running the full ingestion pipeline.

Usage:
    python pipeline/databricks_explore.py
"""

import os
import sys
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / '.env')

DATABRICKS_HOST  = os.getenv('DATABRICKS_HOST', '').rstrip('/')
DATABRICKS_TOKEN = os.getenv('DATABRICKS_TOKEN', '')

def sql(statement: str) -> list:
    """Run a SQL statement on Databricks SQL warehouse and return rows."""
    headers = {'Authorization': f'Bearer {DATABRICKS_TOKEN}', 'Content-Type': 'application/json'}

    # Find a running warehouse
    wh_resp = requests.get(f'{DATABRICKS_HOST}/api/2.0/sql/warehouses', headers=headers, timeout=15)
    wh_resp.raise_for_status()
    warehouses = wh_resp.json().get('warehouses', [])
    if not warehouses:
        print('[explore] No SQL warehouses found. Please start a warehouse in Databricks.')
        sys.exit(1)

    # Pick first running warehouse, else first available
    wh = next((w for w in warehouses if w.get('state') == 'RUNNING'), warehouses[0])
    wh_id = wh['id']
    print(f'[explore] Using warehouse: {wh["name"]} (ID: {wh_id}, state: {wh.get("state")})')

    # Execute statement
    exec_resp = requests.post(
        f'{DATABRICKS_HOST}/api/2.0/sql/statements',
        headers=headers,
        json={
            'warehouse_id': wh_id,
            'statement': statement,
            'wait_timeout': '30s',
        },
        timeout=60,
    )
    exec_resp.raise_for_status()
    data = exec_resp.json()

    status = data.get('status', {}).get('state', '')
    if status not in ('SUCCEEDED',):
        err = data.get('status', {}).get('error', {})
        print(f'[explore] Query failed: {err}')
        return []

    rows = data.get('result', {}).get('data_array', [])
    return rows or []


def explore():
    if not DATABRICKS_HOST or not DATABRICKS_TOKEN:
        print('[explore] ERROR: DATABRICKS_HOST and DATABRICKS_TOKEN must be set in .env')
        sys.exit(1)

    print(f'\n{"="*60}')
    print(f'EnterpriseIQ — Databricks Explorer')
    print(f'Workspace: {DATABRICKS_HOST}')
    print(f'{"="*60}\n')

    # Test connection
    headers = {'Authorization': f'Bearer {DATABRICKS_TOKEN}'}
    try:
        me = requests.get(f'{DATABRICKS_HOST}/api/2.0/preview/scim/v2/Me', headers=headers, timeout=10)
        me.raise_for_status()
        user = me.json()
        print(f'✓ Connected as: {user.get("userName", "unknown")}\n')
    except Exception as e:
        print(f'✗ Connection failed: {e}')
        print('  Check DATABRICKS_HOST and DATABRICKS_TOKEN in your .env file')
        sys.exit(1)

    # List catalogs
    print('--- CATALOGS ---')
    try:
        catalogs = sql('SHOW CATALOGS')
        if not catalogs:
            print('  (no catalogs found or Unity Catalog not enabled)')
        for row in catalogs:
            print(f'  📁 {row[0]}')
    except Exception as e:
        print(f'  Error listing catalogs: {e}')

    # List schemas in main/default catalog
    print('\n--- SCHEMAS (in main catalog) ---')
    try:
        schemas = sql('SHOW SCHEMAS IN main')
        if not schemas:
            schemas = sql('SHOW DATABASES')
        for row in schemas:
            print(f'  📂 {row[0]}')
    except Exception as e:
        print(f'  Error listing schemas: {e}')

    # List all tables across accessible schemas
    print('\n--- TABLES (SHOW TABLES IN ALL SCHEMAS) ---')
    try:
        tables = sql('SELECT table_catalog, table_schema, table_name, table_type FROM information_schema.tables WHERE table_schema NOT IN ("information_schema") LIMIT 50')
        if not tables:
            print('  (no tables found)')
        else:
            for row in tables:
                print(f'  📄 {row[0]}.{row[1]}.{row[2]}  [{row[3]}]')
    except Exception as e:
        # Fallback for non-Unity-Catalog workspaces
        try:
            tables = sql('SHOW TABLES')
            for row in tables:
                print(f'  📄 {row[1]}.{row[0]}')
        except Exception as e2:
            print(f'  Error listing tables: {e2}')

    print('\n--- WHAT TO DO NEXT ---')
    print('1. Find the table(s) with your document/text data above')
    print('2. Update pipeline/ingest.py fetch_from_databricks() with your table name')
    print('3. Run: python pipeline/ingest.py  (without --demo flag)')
    print('4. Update DATABRICKS_HOST in .env to enable live Databricks mode\n')


if __name__ == '__main__':
    explore()
