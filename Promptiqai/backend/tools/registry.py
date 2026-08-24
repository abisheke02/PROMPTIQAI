"""
Tool Registry — central registry mapping tool names to LangChain tool callables.
Agents reference tools by name; this module resolves them to executable functions.
"""

from langchain.tools import tool
from typing import List


def get_tools_by_names(tool_names: List[str]) -> list:
    """
    Given a list of tool name strings, return the corresponding LangChain tools.
    Unknown tool names are silently skipped.
    """
    available = _get_all_tools()
    return [available[name] for name in tool_names if name in available]


def get_available_tool_names() -> list:
    """Return list of all registered tool names."""
    return list(_get_all_tools().keys())


def get_tool_metadata() -> list:
    """Return metadata for all tools (for frontend display)."""
    tools = _get_all_tools()
    return [
        {
            'name': name,
            'description': t.description,
            'icon': _TOOL_ICONS.get(name, '🔧'),
            'category': _TOOL_CATEGORIES.get(name, 'general'),
        }
        for name, t in tools.items()
    ]


# ── Internal registry ────────────────────────────────────────────────────────

_registry_cache = None

def _get_all_tools() -> dict:
    """Lazy-load and cache all tool instances."""
    global _registry_cache
    if _registry_cache is not None:
        return _registry_cache

    from .jenkins import trigger_jenkins_build, get_jenkins_build_status
    from .ansible import run_ansible_playbook
    from .rest_api import call_rest_api
    from .email_tool import send_email_notification
    from .slack_tool import send_slack_message

    _registry_cache = {
        'jenkins': trigger_jenkins_build,
        'jenkins_status': get_jenkins_build_status,
        'ansible': run_ansible_playbook,
        'rest_api': call_rest_api,
        'email': send_email_notification,
        'slack': send_slack_message,
    }
    return _registry_cache


_TOOL_ICONS = {
    'jenkins': '🏗️',
    'jenkins_status': '🏗️',
    'ansible': '⚙️',
    'rest_api': '🌐',
    'email': '📧',
    'slack': '💬',
}

_TOOL_CATEGORIES = {
    'jenkins': 'ci_cd',
    'jenkins_status': 'ci_cd',
    'ansible': 'automation',
    'rest_api': 'integration',
    'email': 'notification',
    'slack': 'notification',
}
