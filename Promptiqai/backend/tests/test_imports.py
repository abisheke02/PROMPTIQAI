"""
Import-sanity tests.

This is the single highest-value test in this suite: nearly every real bug
found and fixed in this project's Phase 5 modules (circular imports, a
docstring split by a misplaced code insertion, a missing `typing` import,
a redaction tool corrupting default connection strings into invalid syntax)
would have been caught immediately by "does this module import without
raising" — instead they were only found by manually starting the server
and reading tracebacks. Keep this test file exhaustive as new modules land.

NOTE: reindex.py is intentionally excluded — it runs live indexing logic
at module scope (no `if __name__ == '__main__':` guard) rather than being
purely declarative, so importing it makes real network calls. That's worth
fixing separately; this test suite shouldn't depend on live Elasticsearch.
"""

import importlib

import pytest

MODULES = [
    "main",
    "crypto_utils",
    "db.audit",
    "agents.executor",
    "agents.models",
    "agents.presets",
    "agents.router",
    "agents.schemas",
    "auth.models",
    "auth.router",
    "auth.sso",
    "connectors.generic_db",
    "connectors.hrms",
    "connectors.jira",
    "connectors.s3",
    "identity.models",
    "identity.router",
    "identity.schemas",
    "industries.banking",
    "industries.base",
    "industries.defence",
    "industries.fraud_detection",
    "industries.healthcare",
    "industries.pharma",
    "industries.rbi_free_ai",
    "industries.router",
    "industries.templates.banking_templates",
    "industries.templates.defence_templates",
    "industries.templates.healthcare_templates",
    "industries.templates.pharma_templates",
    "operations.collector",
    "operations.models",
    "operations.router",
    "rag.agent",
    "rag.generator",
    "rag.judge",
    "rag.pipeline",
    "rag.prompt",
    "rag.reranker",
    "rag.retriever",
    "tenants.middleware",
    "tenants.models",
    "tenants.router",
    "tenants.schemas",
    "tools.ansible",
    "tools.email_tool",
    "tools.jenkins",
    "tools.registry",
    "tools.rest_api",
    "tools.slack_tool",
    "workflows.engine",
    "workflows.models",
    "workflows.router",
    "workflows.scheduler",
    "workflows.schemas",
]


@pytest.mark.parametrize("module_name", MODULES)
def test_module_imports_cleanly(module_name):
    importlib.import_module(module_name)


def test_all_routers_are_registered_on_main_app():
    """main.py wires up 7 sub-routers — catch a router silently dropped from app.include_router."""
    import main

    prefixes = {route.path for route in main.app.routes}
    expected_prefixes = [
        "/agents",
        "/workflows",
        "/tenants",
        "/auth/sso",
        "/identity",
        "/operations",
        "/industries",
    ]
    for prefix in expected_prefixes:
        assert any(p.startswith(prefix) for p in prefixes), (
            f"No route starting with {prefix!r} is registered on the app — "
            "was its router's app.include_router() call removed or is the "
            "prefix wrong?"
        )
