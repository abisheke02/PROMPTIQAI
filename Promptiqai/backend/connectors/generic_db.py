"""
Generic Database Connector — fetches documents from internal SQL databases
for RAG indexing into EnterpriseIQ.

Supports:
- PostgreSQL  (postgresql+psycopg2://user:pass@host:5432/db)
- MySQL       (mysql+pymysql://user:pass@host:3306/db)
- MSSQL       (mssql+pyodbc://user:pass@host:1433/db?driver=ODBC+Driver+18+for+SQL+Server)
- Oracle      (oracle+cx_oracle://user:pass@host:1521/SID)
- SQLite      (sqlite:///path/to/file.db)

Architecture:
- Multiple named "sources" can be configured (e.g. "Policy DB", "Circular DB")
- Each source stores: name, connection string, SQL query, column mapping
- Sources are persisted in the Postgres settings table (JSON)
- Sync pipeline reuses the same chunk → embed → index flow as S3/Databricks

Security notes:
- Connector should use a READ-ONLY database user
- Connection strings are stored in Postgres settings (encrypt at rest in Phase 6)
- SQL queries are executed via SQLAlchemy text() — no f-string interpolation
- Dangerous statements (INSERT/UPDATE/DELETE/DROP/ALTER/TRUNCATE) are blocked

Usage:
    from connectors.generic_db import get_generic_db
    db = get_generic_db()
    db.add_source('policy_db', 'postgresql://...', 'SELECT id, content FROM docs')
    db.sources['policy_db'].test_connection()
    db.sources['policy_db'].sync_to_index()
"""

import os
import re
import logging
from datetime import datetime
from typing import Dict, List, Optional

log = logging.getLogger(__name__)


# ── Dangerous SQL patterns (block writes from the connector) ─────────────

_DANGEROUS_SQL = re.compile(
    r'\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|EXEC)\b',
    re.IGNORECASE,
)


# ── Default column mapping ───────────────────────────────────────────────

DEFAULT_COLUMN_MAP = {
    'id':         'id',
    'content':    'content',
    'department': 'department',
    'doc_type':   'doc_type',
}


# ── Supported database types with default ports ─────────────────────────

DB_TYPES = {
    'postgresql': {'driver': 'postgresql+psycopg2', 'port': 5432, 'label': 'PostgreSQL'},
    'mysql':      {'driver': 'mysql+pymysql',       'port': 3306, 'label': 'MySQL'},
    'mssql':      {'driver': 'mssql+pyodbc',        'port': 1433, 'label': 'SQL Server'},
    'oracle':     {'driver': 'oracle+cx_oracle',     'port': 1521, 'label': 'Oracle'},
    'sqlite':     {'driver': 'sqlite',               'port': None, 'label': 'SQLite'},
}


def build_connection_string(
    db_type: str,
    host: str,
    port: int,
    database: str,
    username: str,
    password: str,
    extra_params: str = '',
) -> str:
    """
    Build a SQLAlchemy connection string from discrete fields.
    This is what the frontend Settings UI calls — users never see raw
    connection strings.
    """
    info = DB_TYPES.get(db_type)
    if not info:
        raise ValueError(f'Unsupported db_type: {db_type}. Supported: {list(DB_TYPES.keys())}')

    driver = info['driver']

    if db_type == 'sqlite':
        return f'sqlite:///{database}'

    url = f'{driver}://{username}:{password}@{host}:{port}/{database}'
    if extra_params:
        url += f'?{extra_params}'
    elif db_type == 'mssql':
        url += '?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes'

    return url


# ══════════════════════════════════════════════════════════════════════════
# DBSource — a single named database source
# ══════════════════════════════════════════════════════════════════════════

class DBSource:
    """
    A named database source configuration.

    Holds connection string, SQL query, and column mapping.
    Provides test_connection(), fetch_documents(), and sync_to_index().
    """

    def __init__(
        self,
        name: str,
        connection_string: str,
        query: str,
        column_map: Dict[str, str] = None,
        description: str = '',
    ):
        self.name = name
        self.connection_string = connection_string
        self.query = query
        self.column_map = {**DEFAULT_COLUMN_MAP, **(column_map or {})}
        self.description = description
        self._engine = None
        self._last_sync: Optional[datetime] = None

    @property
    def engine(self):
        """Lazy-init SQLAlchemy engine with connection pooling."""
        if self._engine is None:
            try:
                from sqlalchemy import create_engine
            except ImportError:
                raise ImportError(
                    'SQLAlchemy is required for the Generic DB connector. '
                    'Install with: pip install SQLAlchemy>=2.0.0'
                )
            self._engine = create_engine(
                self.connection_string,
                pool_pre_ping=True,
                pool_size=2,
                max_overflow=3,
            )
        return self._engine

    def dispose(self):
        """Close all connections. Call on source removal."""
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None

    # ── Connection Test ──────────────────────────────────────────────

    def test_connection(self) -> Dict:
        """
        Verify database connectivity and preview query results.
        Returns connection status, columns, and first 5 rows.
        """
        from sqlalchemy import text

        try:
            with self.engine.connect() as conn:
                # Basic connectivity check
                conn.execute(text('SELECT 1'))

                # Validate query isn't dangerous
                danger = _DANGEROUS_SQL.search(self.query)
                if danger:
                    return {
                        'connected': True,
                        'valid_query': False,
                        'error': (
                            f'Query contains disallowed keyword: {danger.group(1).upper()}. '
                            'The DB connector is read-only — use SELECT queries only.'
                        ),
                    }

                # Preview query (try LIMIT, fall back to fetchmany)
                try:
                    preview_rows = conn.execute(
                        text(f'SELECT * FROM ({self.query}) _preview LIMIT 5')
                    ).fetchall()
                except Exception:
                    try:
                        preview_rows = conn.execute(text(self.query)).fetchmany(5)
                    except Exception as e:
                        return {
                            'connected': True,
                            'valid_query': False,
                            'error': f'Query execution failed: {e}',
                        }

                columns = list(preview_rows[0]._mapping.keys()) if preview_rows else []
                preview = []
                for row in preview_rows:
                    row_dict = {}
                    for k, v in dict(row._mapping).items():
                        # Truncate long content for preview
                        sv = str(v)
                        row_dict[k] = sv[:200] + '...' if len(sv) > 200 else sv
                    preview.append(row_dict)

                # Check column mapping validity
                cm = self.column_map
                mapping_warnings = []
                if columns:
                    if cm.get('content') not in columns:
                        mapping_warnings.append(
                            f'Content column "{cm["content"]}" not found in query results. '
                            f'Available: {columns}'
                        )
                    if cm.get('id') not in columns:
                        mapping_warnings.append(
                            f'ID column "{cm["id"]}" not found — auto-generated IDs will be used.'
                        )

                return {
                    'connected': True,
                    'valid_query': True,
                    'source_name': self.name,
                    'columns': columns,
                    'column_map': self.column_map,
                    'mapping_warnings': mapping_warnings,
                    'preview_rows': len(preview),
                    'preview': preview,
                }

        except Exception as e:
            error_msg = str(e)
            # Provide friendlier error messages
            if 'could not connect' in error_msg.lower() or 'connection refused' in error_msg.lower():
                error_msg = f'Cannot connect to database — check host, port, and firewall rules. ({error_msg})'
            elif 'authentication' in error_msg.lower() or 'password' in error_msg.lower():
                error_msg = f'Authentication failed — check username and password. ({error_msg})'
            return {
                'connected': False,
                'source_name': self.name,
                'error': error_msg,
            }

    # ── Fetch Documents ──────────────────────────────────────────────

    def fetch_documents(self, since: datetime = None, limit: int = 10000) -> List[Dict]:
        """
        Execute the configured query and return mapped documents.

        Args:
            since:  If provided and the query contains ':since', binds it
                    as a timestamp parameter for incremental sync.
            limit:  Max rows to fetch (safety valve, default 10000).

        Returns:
            List of {id, content, department, doc_type}
        """
        from sqlalchemy import text

        # Safety: block dangerous queries
        if _DANGEROUS_SQL.search(self.query):
            raise ValueError('Query contains write operations — blocked for safety.')

        params = {}
        exec_query = self.query

        # Incremental sync support
        if since and ':since' in exec_query:
            params['since'] = since.isoformat()

        with self.engine.connect() as conn:
            result = conn.execute(text(exec_query), params)
            rows = result.fetchmany(limit)

        cm = self.column_map
        documents = []
        for i, row in enumerate(rows):
            row_dict = dict(row._mapping)

            # Map columns with fallbacks
            doc_id = str(row_dict.get(cm.get('id', ''), f'row_{i}'))
            content = str(row_dict.get(cm.get('content', ''), ''))
            department = str(row_dict.get(cm.get('department', ''), 'general'))
            doc_type = str(row_dict.get(cm.get('doc_type', ''), 'db_document'))

            if content.strip():
                documents.append({
                    'id': doc_id,
                    'content': content,
                    'department': department if department != 'None' else 'general',
                    'doc_type': doc_type if doc_type != 'None' else 'db_document',
                })

        return documents

    # ── Row Count ────────────────────────────────────────────────────

    def get_row_count(self) -> int:
        """Get total rows the query would return (for UI progress bar)."""
        from sqlalchemy import text
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(f'SELECT COUNT(*) FROM ({self.query}) _cnt')
                ).fetchone()
                return result[0] if result else 0
        except Exception:
            return -1  # Unknown

    # ── Sync Pipeline ────────────────────────────────────────────────

    def sync_to_index(self, incremental: bool = True) -> Dict:
        """
        Fetch → chunk → embed → index pipeline.
        Mirrors the ingestion pattern in pipeline/ingest.py and connectors/s3.py.
        """
        since = self._last_sync if (incremental and self._last_sync) else None

        try:
            documents = self.fetch_documents(since=since)
        except Exception as e:
            return {'status': 'error', 'source': self.name, 'error': str(e)}

        if not documents:
            return {
                'status': 'success',
                'source': self.name,
                'message': 'No documents to sync' if since else 'Query returned no rows',
                'documents_processed': 0,
                'total_chunks_indexed': 0,
                'synced_at': datetime.now().isoformat(),
            }

        # Import shared ingestion utilities
        try:
            from main import _chunk_text, _embed, _es, _ensure_index
            _ensure_index()
        except ImportError:
            return {'status': 'error', 'source': self.name, 'error': 'Cannot import ingestion functions'}

        total_chunks = 0
        results = []
        errors = 0

        for doc in documents:
            try:
                chunks = _chunk_text(doc['content'])
                if not chunks:
                    continue

                doc_id_base = f'db_{self.name}_{doc["id"]}'.replace(' ', '_')

                for i, chunk in enumerate(chunks):
                    vector = _embed(chunk)
                    _es('POST', 'promptiq_docs/_doc', {
                        'content': chunk,
                        'vector': vector,
                        'doc_id': f'{doc_id_base}_chunk{i}',
                        'department': doc['department'],
                        'doc_type': doc['doc_type'],
                        'chunk_index': i,
                    })
                    total_chunks += 1

                results.append({
                    'id': doc['id'],
                    'status': 'indexed',
                    'chunks': len(chunks),
                    'department': doc['department'],
                })

            except Exception as e:
                results.append({'id': doc['id'], 'status': 'error', 'error': str(e)})
                errors += 1
                log.error(f'[generic_db] Error indexing doc {doc["id"]} from {self.name}: {e}')

        self._last_sync = datetime.now()

        return {
            'status': 'success' if errors == 0 else 'partial',
            'source': self.name,
            'documents_processed': len(results),
            'documents_indexed': sum(1 for r in results if r.get('status') == 'indexed'),
            'documents_errored': errors,
            'total_chunks_indexed': total_chunks,
            'synced_at': self._last_sync.isoformat(),
            'incremental': since is not None,
        }

    # ── Delete Indexed Docs ──────────────────────────────────────────

    def delete_indexed_documents(self) -> Dict:
        """Remove all documents from this source from the ES index."""
        try:
            from main import _es
            result = _es('POST', 'promptiq_docs/_delete_by_query', {
                'query': {
                    'prefix': {'doc_id': f'db_{self.name}_'},
                },
            })
            deleted = result.get('deleted', 0)
            return {'status': 'success', 'source': self.name, 'documents_deleted': deleted}
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

    # ── Serialisation ────────────────────────────────────────────────

    def to_dict(self) -> Dict:
        """Serialise for persistence (stored in Postgres settings)."""
        return {
            'name': self.name,
            'connection_string': self.connection_string,
            'query': self.query,
            'column_map': self.column_map,
            'description': self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'DBSource':
        """Deserialise from settings store."""
        return cls(
            name=data['name'],
            connection_string=data['connection_string'],
            query=data['query'],
            column_map=data.get('column_map'),
            description=data.get('description', ''),
        )

    def get_config_summary(self) -> Dict:
        """Config summary for API responses (connection string masked)."""
        cs = self.connection_string
        # Mask password in connection string
        masked = re.sub(r'://([^:]+):([^@]+)@', r'://\1:***@', cs)
        return {
            'name': self.name,
            'description': self.description,
            'connection_string_masked': masked,
            'query_preview': self.query[:150] + ('...' if len(self.query) > 150 else ''),
            'column_map': self.column_map,
            'last_sync': self._last_sync.isoformat() if self._last_sync else None,
        }


# ══════════════════════════════════════════════════════════════════════════
# GenericDBConnector — manages multiple named sources
# ══════════════════════════════════════════════════════════════════════════

class GenericDBConnector:
    """
    Manages multiple named database sources.
    Sources are persisted in the Postgres settings table as JSON.
    """

    def __init__(self):
        self.sources: Dict[str, DBSource] = {}
        self._load_from_settings()

    def _load_from_settings(self):
        """Load saved sources from app settings."""
        try:
            from db.audit import get_settings
            settings = get_settings()
            sources_config = settings.get('db_sources', [])
            for cfg in sources_config:
                try:
                    source = DBSource.from_dict(cfg)
                    self.sources[source.name] = source
                except Exception as e:
                    log.warning(f'[generic_db] Failed to load source: {e}')
        except Exception:
            pass  # Settings table not available at startup

    def _persist_sources(self):
        """Save current sources to app settings table."""
        from db.audit import get_settings, save_settings
        settings = get_settings()
        settings['db_sources'] = [s.to_dict() for s in self.sources.values()]
        save_settings(settings)

    # ── CRUD ─────────────────────────────────────────────────────────

    def add_source(
        self,
        name: str,
        connection_string: str,
        query: str,
        column_map: Dict = None,
        description: str = '',
        persist: bool = True,
    ) -> Dict:
        """Register a new database source."""
        if name in self.sources:
            return {'status': 'error', 'error': f'Source "{name}" already exists — use update_source or pick a different name'}

        # Validate query safety
        if _DANGEROUS_SQL.search(query):
            return {'status': 'error', 'error': 'Query contains write operations (INSERT/UPDATE/DELETE/DROP etc.) — only SELECT queries are allowed'}

        source = DBSource(name, connection_string, query, column_map, description)
        self.sources[name] = source

        if persist:
            self._persist_sources()

        return {'status': 'added', 'source': name}

    def update_source(
        self,
        name: str,
        connection_string: str = None,
        query: str = None,
        column_map: Dict = None,
        description: str = None,
    ) -> Dict:
        """Update an existing source's configuration."""
        if name not in self.sources:
            return {'status': 'error', 'error': f'Source "{name}" not found'}

        source = self.sources[name]
        source.dispose()  # Close existing connections

        if connection_string is not None:
            source.connection_string = connection_string
            source._engine = None  # Force reconnect

        if query is not None:
            if _DANGEROUS_SQL.search(query):
                return {'status': 'error', 'error': 'Query contains write operations — blocked'}
            source.query = query

        if column_map is not None:
            source.column_map = {**DEFAULT_COLUMN_MAP, **column_map}

        if description is not None:
            source.description = description

        self._persist_sources()
        return {'status': 'updated', 'source': name}

    def remove_source(self, name: str) -> Dict:
        """Remove a registered database source."""
        if name not in self.sources:
            return {'status': 'error', 'error': f'Source "{name}" not found'}

        self.sources[name].dispose()
        del self.sources[name]
        self._persist_sources()
        return {'status': 'removed', 'source': name}

    def list_sources(self) -> List[Dict]:
        """List all sources with masked config summaries."""
        return [s.get_config_summary() for s in self.sources.values()]

    def get_source(self, name: str) -> Optional[DBSource]:
        """Get a source by name, or None."""
        return self.sources.get(name)


# ── Singleton ────────────────────────────────────────────────────────────

_connector: Optional[GenericDBConnector] = None


def get_generic_db() -> GenericDBConnector:
    """Get or create the Generic DB connector singleton."""
    global _connector
    if _connector is None:
        _connector = GenericDBConnector()
    return _connector


def reload_generic_db() -> GenericDBConnector:
    """Force reload from settings (after settings update)."""
    global _connector
    _connector = GenericDBConnector()
    return _connector
