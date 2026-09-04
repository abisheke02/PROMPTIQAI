"""
S3 Connector — fetches documents from AWS S3 buckets for RAG indexing.

Supports:
- AWS S3 (any region)
- S3-compatible stores (MinIO, Ceph, Wasabi) via custom endpoint URL
- PDF, TXT, DOCX, CSV file types
- Incremental sync (only new/modified files since last sync)
- Department inference from folder prefix

Configuration via env vars (or Settings UI — stored in Postgres):
    S3_ACCESS_KEY, S3_SECRET_KEY, S3_REGION, S3_BUCKET,
    S3_PREFIX, S3_ENDPOINT_URL

Usage:
    from connectors.s3 import get_s3
    s3 = get_s3()
    s3.test_connection()        # verify access
    s3.list_objects()           # list files
    s3.sync_to_index()          # full pipeline: fetch → extract → chunk → embed → index
"""

import os
import io
import logging
from datetime import datetime
from typing import List, Dict, Optional

log = logging.getLogger(__name__)


class S3Connector:
    """
    Connects to an S3 bucket and syncs documents into the EnterpriseIQ
    Elasticsearch index via the shared ingestion pipeline.
    """

    def __init__(self, config: Dict = None):
        """
        Initialise from explicit config dict or fall back to env vars.
        Config dict takes priority — this is how the Settings UI passes
        saved credentials without restarting the server.
        """
        cfg = config or {}
        self.access_key   = cfg.get('s3_access_key')   or os.getenv('S3_ACCESS_KEY', '')
        self.secret_key   = cfg.get('s3_secret_key')   or os.getenv('S3_SECRET_KEY', '')
        self.region       = cfg.get('s3_region')        or os.getenv('S3_REGION', 'ap-south-1')
        self.endpoint_url = cfg.get('s3_endpoint_url')  or os.getenv('S3_ENDPOINT_URL', '')
        self.bucket       = cfg.get('s3_bucket')        or os.getenv('S3_BUCKET', '')
        self.prefix       = cfg.get('s3_prefix')        or os.getenv('S3_PREFIX', '')
        self._client      = None
        self._last_sync: Optional[datetime] = None

        # Supported file extensions
        self.SUPPORTED_TYPES = {'.pdf', '.txt', '.docx', '.csv', '.doc', '.md'}

    # ── Properties ───────────────────────────────────────────────────────

    @property
    def configured(self) -> bool:
        """Whether minimum configuration is present (bucket name)."""
        return bool(self.bucket)

    @property
    def client(self):
        """Lazy-init S3 client. Reconnects if config changed."""
        if self._client is None:
            try:
                import boto3
                from botocore.config import Config
            except ImportError:
                raise ImportError(
                    'boto3 is required for the S3 connector. '
                    'Install with: pip install boto3>=1.28.0'
                )

            kwargs = {
                'service_name': 's3',
                'region_name': self.region,
                'config': Config(
                    signature_version='s3v4',
                    connect_timeout=10,
                    read_timeout=30,
                    retries={'max_attempts': 3},
                ),
            }
            if self.access_key and self.secret_key:
                kwargs['aws_access_key_id'] = self.access_key
                kwargs['aws_secret_access_key'] = self.secret_key
            if self.endpoint_url:
                kwargs['endpoint_url'] = self.endpoint_url

            self._client = boto3.client(**kwargs)
        return self._client

    def reset_client(self):
        """Force client reconnection (e.g. after config change from UI)."""
        self._client = None

    # ── Connection Test ──────────────────────────────────────────────────

    def test_connection(self) -> Dict:
        """
        Verify S3 credentials and bucket access.
        Returns connection status, file count, and bucket metadata.
        """
        if not self.configured:
            return {
                'connected': False,
                'error': 'S3_BUCKET not configured — set bucket name in Settings or .env',
            }
        try:
            self.client.head_bucket(Bucket=self.bucket)
            objects = self.list_objects()
            total_size = sum(o['size'] for o in objects)
            return {
                'connected': True,
                'bucket': self.bucket,
                'prefix': self.prefix or '(root)',
                'region': self.region,
                'endpoint': self.endpoint_url or 'AWS S3',
                'file_count': len(objects),
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'file_types': self._count_types(objects),
            }
        except Exception as e:
            error_msg = str(e)
            if 'NoSuchBucket' in error_msg:
                error_msg = f'Bucket "{self.bucket}" does not exist'
            elif '403' in error_msg or 'AccessDenied' in error_msg:
                error_msg = f'Access denied to bucket "{self.bucket}" — check credentials'
            elif 'EndpointConnectionError' in error_msg:
                error_msg = f'Cannot connect to S3 endpoint — check region or endpoint URL'
            return {'connected': False, 'error': error_msg}

    # ── List Objects ─────────────────────────────────────────────────────

    def list_objects(
        self,
        prefix: str = None,
        since: datetime = None,
        file_types: List[str] = None,
    ) -> List[Dict]:
        """
        List objects in the bucket matching filters.

        Args:
            prefix:     Override the default prefix from config
            since:      Only files modified after this timestamp (incremental sync)
            file_types: Filter by extension, e.g. ['.pdf', '.txt']. None = all supported

        Returns:
            List of {key, size, last_modified, etag, extension}
        """
        if not self.configured:
            return []

        search_prefix = prefix if prefix is not None else self.prefix
        allowed_ext = set(
            ft.lower() if ft.startswith('.') else f'.{ft.lower()}'
            for ft in (file_types or self.SUPPORTED_TYPES)
        )

        paginator = self.client.get_paginator('list_objects_v2')
        page_args = {'Bucket': self.bucket}
        if search_prefix:
            page_args['Prefix'] = search_prefix

        objects = []
        for page in paginator.paginate(**page_args):
            for obj in page.get('Contents', []):
                key = obj['Key']

                # Skip "directories" (keys ending with /)
                if key.endswith('/'):
                    continue

                # Extract extension
                ext = ''
                if '.' in key.rsplit('/', 1)[-1]:
                    ext = '.' + key.rsplit('.', 1)[-1].lower()

                # Filter by file type
                if ext not in allowed_ext:
                    continue

                # Incremental: skip files not modified since last sync
                last_modified = obj['LastModified']
                if since and last_modified.replace(tzinfo=None) <= since:
                    continue

                objects.append({
                    'key': key,
                    'size': obj['Size'],
                    'last_modified': last_modified.isoformat(),
                    'etag': obj.get('ETag', '').strip('"'),
                    'extension': ext,
                })

        return objects

    # ── Download & Extract ───────────────────────────────────────────────

    def download_file(self, key: str) -> bytes:
        """Download a single file from S3 as raw bytes."""
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response['Body'].read()

    def extract_text(self, key: str, content: bytes) -> str:
        """
        Extract plain text from file content based on extension.
        Supports: .pdf, .txt, .md, .docx, .csv
        """
        ext = ''
        if '.' in key.rsplit('/', 1)[-1]:
            ext = '.' + key.rsplit('.', 1)[-1].lower()

        if ext == '.pdf':
            try:
                from pypdf import PdfReader
                reader = PdfReader(io.BytesIO(content))
                pages = [p.extract_text() or '' for p in reader.pages]
                return '\n'.join(pages)
            except Exception as e:
                log.warning(f'[s3] PDF extraction failed for {key}: {e}')
                return ''

        elif ext == '.docx':
            try:
                from docx import Document
                doc = Document(io.BytesIO(content))
                paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
                return '\n'.join(paragraphs)
            except ImportError:
                log.warning('[s3] python-docx not installed — cannot extract .docx')
                return ''
            except Exception as e:
                log.warning(f'[s3] DOCX extraction failed for {key}: {e}')
                return ''

        elif ext == '.csv':
            text = content.decode('utf-8', errors='ignore')
            lines = text.strip().split('\n')
            if len(lines) > 1:
                return f'CSV Headers: {lines[0]}\n' + '\n'.join(lines[1:])
            return text

        else:  # .txt, .md, and fallback
            return content.decode('utf-8', errors='ignore')

    # ── Department Inference ─────────────────────────────────────────────

    @staticmethod
    def infer_department(key: str, default_prefix: str = '') -> str:
        """
        Infer department from the S3 key path.

        Strategy:
        - Strip the configured prefix
        - Use the first folder after the prefix as department
        - Normalise: lowercase, spaces → underscores, title case

        Examples:
            prefix='policies/' key='policies/compliance/doc.pdf' → 'compliance'
            prefix=''          key='risk_management/doc.pdf'     → 'risk_management'
            prefix=''          key='doc.pdf'                     → 'general'
        """
        remainder = key
        if default_prefix and remainder.startswith(default_prefix):
            remainder = remainder[len(default_prefix):]

        parts = remainder.strip('/').split('/')
        if len(parts) > 1:
            dept = parts[0].strip().lower().replace(' ', '_')
            return dept if dept else 'general'
        return 'general'

    # ── Sync Pipeline ────────────────────────────────────────────────────

    def sync_to_index(self, incremental: bool = True) -> Dict:
        """
        Full sync pipeline: list → download → extract → chunk → embed → index.

        Uses the same _chunk_text, _embed, _es, _ensure_index functions
        as main.py /upload endpoint for consistency.

        Args:
            incremental: If True and a previous sync exists, only process
                         new/modified files.

        Returns:
            Sync summary with per-file results.
        """
        if not self.configured:
            return {'status': 'error', 'error': 'S3_BUCKET not configured'}

        # Determine incremental cutoff
        since = self._last_sync if (incremental and self._last_sync) else None

        # List files
        try:
            objects = self.list_objects(since=since)
        except Exception as e:
            return {'status': 'error', 'error': f'Failed to list S3 objects: {e}'}

        if not objects:
            return {
                'status': 'success',
                'message': 'No new files to sync' if since else 'No supported files found',
                'files_processed': 0,
                'total_chunks_indexed': 0,
                'synced_at': datetime.now().isoformat(),
            }

        # Import shared ingestion utilities from main module
        # These are the same functions used by /upload
        try:
            from main import _chunk_text, _embed, _es, _ensure_index
            _ensure_index()
        except ImportError:
            return {'status': 'error', 'error': 'Cannot import ingestion functions from main'}

        results = []
        total_chunks = 0
        errors = 0

        for obj in objects:
            file_result = {
                'key': obj['key'],
                'size': obj['size'],
                'extension': obj['extension'],
            }
            try:
                # 1. Download
                content = self.download_file(obj['key'])

                # 2. Extract text
                text = self.extract_text(obj['key'], content)
                if not text.strip():
                    file_result['status'] = 'skipped'
                    file_result['reason'] = 'No text content extracted'
                    results.append(file_result)
                    continue

                # 3. Chunk
                chunks = _chunk_text(text)
                if not chunks:
                    file_result['status'] = 'skipped'
                    file_result['reason'] = 'Text too short to chunk'
                    results.append(file_result)
                    continue

                # 4. Infer metadata
                doc_id_base = 's3_' + obj['key'].replace('/', '__').replace('.', '_')
                department = self.infer_department(obj['key'], self.prefix)

                # 5. Embed & Index each chunk
                for i, chunk in enumerate(chunks):
                    vector = _embed(chunk)
                    _es('POST', 'promptiq_docs/_doc', {
                        'content': chunk,
                        'vector': vector,
                        'doc_id': f'{doc_id_base}_chunk{i}',
                        'department': department,
                        'doc_type': 's3_document',
                        'chunk_index': i,
                    })
                    total_chunks += 1

                file_result['status'] = 'indexed'
                file_result['chunks'] = len(chunks)
                file_result['department'] = department
                file_result['text_length'] = len(text)

            except Exception as e:
                file_result['status'] = 'error'
                file_result['error'] = str(e)
                errors += 1
                log.error(f'[s3] Error processing {obj["key"]}: {e}')

            results.append(file_result)

        # Update last sync timestamp
        self._last_sync = datetime.now()

        return {
            'status': 'success' if errors == 0 else 'partial',
            'files_processed': len(results),
            'files_indexed': sum(1 for r in results if r.get('status') == 'indexed'),
            'files_skipped': sum(1 for r in results if r.get('status') == 'skipped'),
            'files_errored': errors,
            'total_chunks_indexed': total_chunks,
            'synced_at': self._last_sync.isoformat(),
            'incremental': since is not None,
            'files': results,
        }

    # ── Delete Indexed S3 Documents ──────────────────────────────────────

    def delete_indexed_documents(self) -> Dict:
        """
        Remove all S3-sourced documents from the Elasticsearch index.
        Useful before a full re-sync. Only deletes docs with doc_type='s3_document'.
        """
        try:
            from main import _es
            result = _es('POST', 'promptiq_docs/_delete_by_query', {
                'query': {'term': {'doc_type': 's3_document'}},
            })
            deleted = result.get('deleted', 0)
            return {'status': 'success', 'documents_deleted': deleted}
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

    # ── Helpers ──────────────────────────────────────────────────────────

    @staticmethod
    def _count_types(objects: List[Dict]) -> Dict[str, int]:
        """Count files per extension."""
        counts = {}
        for obj in objects:
            ext = obj.get('extension', 'unknown')
            counts[ext] = counts.get(ext, 0) + 1
        return counts


# ── Singleton ────────────────────────────────────────────────────────────

_connector: Optional[S3Connector] = None


def get_s3(config: Dict = None) -> S3Connector:
    """
    Get or create the S3 connector singleton.
    Pass config dict to override env vars (e.g. from Settings UI).
    """
    global _connector
    if _connector is None or config is not None:
        _connector = S3Connector(config)
    return _connector


def reload_s3_from_settings():
    """
    Reload S3 connector from the app settings table.
    Called after settings are updated via the UI.
    """
    try:
        from db.audit import get_settings
        settings = get_settings()
        s3_config = {
            's3_access_key': settings.get('s3_access_key', ''),
            's3_secret_key': settings.get('s3_secret_key', ''),
            's3_region': settings.get('s3_region', 'ap-south-1'),
            's3_bucket': settings.get('s3_bucket', ''),
            's3_prefix': settings.get('s3_prefix', ''),
            's3_endpoint_url': settings.get('s3_endpoint_url', ''),
        }
        return get_s3(s3_config)
    except Exception:
        return get_s3()
