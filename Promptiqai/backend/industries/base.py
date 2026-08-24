"""
Base Industry Module — abstract class for all industry-specific configurations.

Every industry module inherits from IndustryModule and provides:
- Compliance standards relevant to that sector
- Document types that the module can process
- Specialized system prompts for the RAG pipeline
- Required tools for the domain
- Response validation logic
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import datetime


class IndustryModule(ABC):
    """Base class for all industry modules."""

    name: str = ''
    display_name: str = ''
    description: str = ''
    icon: str = '🏢'
    compliance_standards: List[str] = []
    document_types: List[Dict[str, str]] = []
    specialized_prompts: Dict[str, str] = {}
    required_tools: List[str] = []
    is_active: bool = True

    def get_system_prompt(self, query_type: str = 'general') -> str:
        """
        Get the specialized system prompt for this industry.
        Falls back to a general enterprise prompt if query_type not found.
        """
        if query_type in self.specialized_prompts:
            return self.specialized_prompts[query_type]
        return self.specialized_prompts.get('general', self._default_prompt())

    def _default_prompt(self) -> str:
        """Default system prompt when no specific type matches."""
        standards = ', '.join(self.compliance_standards[:3])
        return (
            f"You are an AI assistant specialized in {self.display_name}. "
            f"You must comply with {standards} standards at all times. "
            f"Always cite source documents. Never speculate or guess. "
            f"If the information is not in the provided documents, say so clearly."
        )

    def get_compliance_checklist(self) -> List[Dict[str, str]]:
        """
        Return a compliance checklist for this industry.
        Each item has: id, standard, requirement, category, severity.
        """
        checklist = []
        for i, standard in enumerate(self.compliance_standards):
            checklist.append({
                'id': f'{self.name}_compliance_{i+1}',
                'standard': standard,
                'requirement': f'Ensure all responses comply with {standard} guidelines',
                'category': 'mandatory',
                'severity': 'high',
                'status': 'active',
            })
        return checklist

    def validate_document_type(self, doc_type: str) -> bool:
        """Check if a document type is valid for this industry."""
        valid_types = [d['type'] for d in self.document_types]
        return doc_type.lower() in [t.lower() for t in valid_types]

    def get_industry_tools(self) -> List[str]:
        """Return list of tool names required by this industry."""
        return self.required_tools

    def validate_response(self, response_text: str) -> Dict[str, any]:
        """
        Validate an AI-generated response against industry compliance rules.
        Returns: {valid: bool, issues: list, warnings: list}
        """
        return {'valid': True, 'issues': [], 'warnings': []}

    def get_config(self) -> Dict:
        """Serialize module configuration for API responses."""
        return {
            'name': self.name,
            'display_name': self.display_name,
            'description': self.description,
            'icon': self.icon,
            'compliance_standards': self.compliance_standards,
            'document_types': self.document_types,
            'required_tools': self.required_tools,
            'is_active': self.is_active,
            'compliance_count': len(self.compliance_standards),
            'doc_type_count': len(self.document_types),
        }


# ── Module Registry ──────────────────────────────────────────────────────────

_registry: Dict[str, IndustryModule] = {}


def register_module(module: IndustryModule):
    """Register an industry module in the global registry."""
    _registry[module.name] = module


def get_module(name: str) -> Optional[IndustryModule]:
    """Get a registered industry module by name."""
    return _registry.get(name)


def list_modules() -> List[IndustryModule]:
    """List all registered industry modules."""
    return list(_registry.values())


def init_all_modules():
    """Initialize and register all industry modules."""
    from .healthcare import HealthcareModule
    from .pharma import PharmaModule
    from .defence import DefenceModule
    from .banking import BankingModule

    for ModuleClass in [HealthcareModule, PharmaModule, DefenceModule, BankingModule]:
        module = ModuleClass()
        register_module(module)

    return _registry
