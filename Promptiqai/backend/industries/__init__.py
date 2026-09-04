"""
EnterpriseIQ Industry Modules — domain-specific configurations for regulated sectors.

Each industry module provides:
- Compliance standards and checklists
- Document type schemas
- Specialized system prompts for RAG queries
- Industry-specific tools
- Response validation (PII checks, classification guards, disclaimers)
"""

from .base import IndustryModule, get_module, list_modules
from .healthcare import HealthcareModule
from .pharma import PharmaModule
from .defence import DefenceModule
from .banking import BankingModule
from .fraud_detection import FraudDetectionEngine
from .rbi_free_ai import generate_compliance_report, generate_compliance_summary

__all__ = [
    'IndustryModule', 'get_module', 'list_modules',
    'HealthcareModule', 'PharmaModule', 'DefenceModule', 'BankingModule',
    'FraudDetectionEngine',
    'generate_compliance_report', 'generate_compliance_summary',
]
