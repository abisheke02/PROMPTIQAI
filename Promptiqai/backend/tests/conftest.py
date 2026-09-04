"""
Shared pytest fixtures. Sets required env vars *before* any app module is
imported, since several modules (main.py, crypto_utils.py, each router's
auth block) read them at import/module-eval time, not lazily.
"""

import os
import sys

os.environ.setdefault('JWT_SECRET', 'test-secret-do-not-use-in-production')
os.environ.setdefault('JWT_ALGORITHM', 'HS256')
os.environ.setdefault('JWT_EXPIRE_HOURS', '8')
os.environ.setdefault('ENCRYPTION_KEY', 'zQqF8y3sKm7nQe2xVjT5wL9pR1cA4dH6uY0iO3bN7fk=')  # test-only Fernet key
os.environ.setdefault('ELASTIC_URL', 'http://localhost:9200')
os.environ.setdefault('OLLAMA_URL', 'http://localhost:11434')
os.environ.setdefault(
    'DB_URL',
    'postgresql://admin:demo123@localhost:5434/promptiq',
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
