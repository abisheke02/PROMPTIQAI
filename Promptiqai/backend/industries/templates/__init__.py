"""
Industry Templates — pre-built prompt templates and response formats
for each industry vertical.
"""

from .healthcare_templates import HEALTHCARE_TEMPLATES
from .banking_templates import BANKING_TEMPLATES
from .defence_templates import DEFENCE_TEMPLATES
from .pharma_templates import PHARMA_TEMPLATES

ALL_TEMPLATES = {
    'healthcare': HEALTHCARE_TEMPLATES,
    'banking': BANKING_TEMPLATES,
    'defence': DEFENCE_TEMPLATES,
    'pharma': PHARMA_TEMPLATES,
}


def get_template(industry: str, template_name: str) -> dict:
    """Get a specific template by industry and name."""
    templates = ALL_TEMPLATES.get(industry, {})
    return templates.get(template_name, {})


def list_templates(industry: str = None) -> dict:
    """List all available templates, optionally filtered by industry."""
    if industry:
        return {industry: list(ALL_TEMPLATES.get(industry, {}).keys())}
    return {k: list(v.keys()) for k, v in ALL_TEMPLATES.items()}
