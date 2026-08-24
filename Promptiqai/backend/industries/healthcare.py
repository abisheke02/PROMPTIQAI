"""
Healthcare Industry Module — HIPAA, NABH, HL7 FHIR compliance.

Provides:
- Patient data handling with PII detection and anonymization
- HIPAA compliance validation on AI responses
- Clinical research document schemas
- Medical query system prompts (never diagnose, always cite)
"""

import re
from typing import Dict, List
from .base import IndustryModule


class HealthcareModule(IndustryModule):
    """Healthcare industry module with HIPAA compliance and PII protection."""

    name = 'healthcare'
    display_name = 'Healthcare & Life Sciences'
    description = (
        'HIPAA-compliant AI for hospitals, clinics, and healthcare systems. '
        'Handles patient records, clinical research, and medical documentation '
        'with full PII protection and audit trails.'
    )
    icon = '🏥'

    compliance_standards = [
        'HIPAA (Health Insurance Portability and Accountability Act)',
        'HL7 FHIR (Fast Healthcare Interoperability Resources)',
        'NABH (National Accreditation Board for Hospitals - India)',
        'HITECH Act',
        'DISHA (Digital Information Security in Healthcare Act - India)',
        'ICD-10 Coding Standards',
    ]

    document_types = [
        {'type': 'patient_record', 'label': 'Patient Records', 'sensitivity': 'high',
         'description': 'EHR/EMR records including demographics, diagnoses, treatments'},
        {'type': 'clinical_trial', 'label': 'Clinical Trial Data', 'sensitivity': 'high',
         'description': 'Trial protocols, consent forms, outcome data'},
        {'type': 'discharge_summary', 'label': 'Discharge Summaries', 'sensitivity': 'high',
         'description': 'Patient discharge notes, follow-up instructions'},
        {'type': 'lab_report', 'label': 'Lab Reports', 'sensitivity': 'medium',
         'description': 'Pathology, radiology, and diagnostic test results'},
        {'type': 'insurance_claim', 'label': 'Insurance Claims', 'sensitivity': 'medium',
         'description': 'Claim forms, pre-authorization, denial letters'},
        {'type': 'prescription', 'label': 'Prescription Records', 'sensitivity': 'high',
         'description': 'Medication orders, dosage instructions, refill history'},
    ]

    required_tools = [
        'patient_record_search',
        'anonymize_pii',
        'clinical_trial_lookup',
        'icd_code_lookup',
    ]

    specialized_prompts = {
        'general': (
            "You are a HIPAA-compliant healthcare AI assistant for EnterpriseIQ. "
            "CRITICAL RULES:\n"
            "1. NEVER provide medical diagnoses or treatment recommendations.\n"
            "2. ALWAYS cite the specific source document for every claim.\n"
            "3. NEVER reproduce patient-identifiable information (names, SSN, MRN, DOB) in responses.\n"
            "4. If asked about specific patient data, refer to records by anonymized identifiers only.\n"
            "5. When discussing medications, always include 'consult healthcare provider' disclaimer.\n"
            "6. If the answer is not in the provided documents, state: "
            "'This information is not available in the current knowledge base. "
            "Please consult the appropriate medical professional.'\n\n"
            "You serve healthcare administrators, researchers, and compliance teams — NOT patients directly."
        ),
        'clinical_research': (
            "You are a clinical research assistant. Summarize trial data accurately, "
            "citing protocol numbers and study phases. Never extrapolate beyond documented findings. "
            "Include confidence intervals and sample sizes when available. "
            "Flag any adverse events mentioned in the source material."
        ),
        'compliance_audit': (
            "You are a healthcare compliance auditor assistant. Review documents against "
            "HIPAA, NABH, and HITECH requirements. Identify gaps in documentation, "
            "flag potential violations, and recommend corrective actions. "
            "Always reference the specific regulation section (e.g., 45 CFR § 164.502)."
        ),
        'anonymization': (
            "You are tasked with reviewing text for Protected Health Information (PHI). "
            "Identify and flag: patient names, dates of birth, Social Security Numbers, "
            "Medical Record Numbers, phone numbers, email addresses, physical addresses, "
            "account numbers, certificate/license numbers, vehicle identifiers, "
            "device identifiers, URLs, IP addresses, biometric identifiers, "
            "and full-face photographs. Replace identified PHI with [REDACTED] markers."
        ),
    }

    # ── PHI Detection Patterns ──────────────────────────────────────────────

    PHI_PATTERNS = {
        'ssn': re.compile(r'\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b'),
        'mrn': re.compile(r'\b(?:MRN|Medical Record|Patient ID)[:#\s]*\d{4,12}\b', re.IGNORECASE),
        'dob': re.compile(
            r'\b(?:DOB|Date of Birth|Born)[:\s]*'
            r'(?:\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}|\d{4}[/\-]\d{2}[/\-]\d{2})\b',
            re.IGNORECASE
        ),
        'phone': re.compile(r'\b(?:\+91[-\s]?)?[6-9]\d{9}\b|\b\(\d{3}\)\s?\d{3}[-\s]?\d{4}\b'),
        'email': re.compile(r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Z|a-z]{2,}\b'),
        'aadhaar': re.compile(r'\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b'),
        'pan': re.compile(r'\b[A-Z]{5}\d{4}[A-Z]\b'),
        'ip_address': re.compile(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b'),
        'credit_card': re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b'),
    }

    def validate_response(self, response_text: str) -> Dict:
        """
        Validate an AI response for HIPAA compliance.
        Checks for PHI leakage in the generated text.
        """
        issues = []
        warnings = []

        for phi_type, pattern in self.PHI_PATTERNS.items():
            matches = pattern.findall(response_text)
            if matches:
                issues.append({
                    'type': 'phi_detected',
                    'category': phi_type,
                    'count': len(matches),
                    'severity': 'critical',
                    'message': f'Potential {phi_type.upper()} detected in response ({len(matches)} instance(s))',
                    'recommendation': f'Remove or redact {phi_type.upper()} before delivering response',
                })

        # Check for medical diagnosis language
        diagnosis_patterns = [
            r'\byou have\b.*\b(?:disease|condition|disorder|syndrome)\b',
            r'\byour diagnosis\b',
            r'\bI diagnose\b',
            r'\btreatment plan for you\b',
        ]
        for dp in diagnosis_patterns:
            if re.search(dp, response_text, re.IGNORECASE):
                warnings.append({
                    'type': 'diagnosis_language',
                    'severity': 'high',
                    'message': 'Response contains language that may be interpreted as medical diagnosis',
                    'recommendation': 'Add disclaimer: "This is informational only. Consult a healthcare professional."',
                })
                break

        # Check for missing citation
        if len(response_text) > 200 and 'source' not in response_text.lower():
            warnings.append({
                'type': 'missing_citation',
                'severity': 'medium',
                'message': 'Response does not appear to cite source documents',
                'recommendation': 'Include source document references for traceability',
            })

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'phi_scan_complete': True,
            'compliance_standards_checked': ['HIPAA', 'HITECH'],
        }

    def anonymize_text(self, text: str) -> Dict[str, any]:
        """
        Anonymize PHI in text by replacing with [REDACTED] markers.
        Returns anonymized text and count of redactions made.
        """
        anonymized = text
        redaction_count = 0

        for phi_type, pattern in self.PHI_PATTERNS.items():
            matches = pattern.findall(anonymized)
            if matches:
                redaction_count += len(matches)
                anonymized = pattern.sub(f'[REDACTED_{phi_type.upper()}]', anonymized)

        return {
            'original_length': len(text),
            'anonymized_text': anonymized,
            'redactions_made': redaction_count,
            'phi_types_found': [
                phi_type for phi_type, pattern in self.PHI_PATTERNS.items()
                if pattern.search(text)
            ],
        }

    def get_compliance_checklist(self) -> List[Dict[str, str]]:
        """HIPAA-specific compliance checklist."""
        return [
            {'id': 'hipaa_1', 'standard': 'HIPAA', 'requirement': 'All PHI must be encrypted at rest and in transit',
             'category': 'Privacy Rule', 'severity': 'critical', 'status': 'active'},
            {'id': 'hipaa_2', 'standard': 'HIPAA', 'requirement': 'Access to patient records requires role-based authorization',
             'category': 'Security Rule', 'severity': 'critical', 'status': 'active'},
            {'id': 'hipaa_3', 'standard': 'HIPAA', 'requirement': 'All data access must be logged in immutable audit trail',
             'category': 'Security Rule', 'severity': 'critical', 'status': 'active'},
            {'id': 'hipaa_4', 'standard': 'HIPAA', 'requirement': 'Minimum necessary standard — only access data needed for task',
             'category': 'Privacy Rule', 'severity': 'high', 'status': 'active'},
            {'id': 'hipaa_5', 'standard': 'HIPAA', 'requirement': 'Breach notification within 60 days of discovery',
             'category': 'Breach Notification Rule', 'severity': 'critical', 'status': 'active'},
            {'id': 'hipaa_6', 'standard': 'HIPAA', 'requirement': 'Business Associate Agreements (BAA) required for all vendors',
             'category': 'Privacy Rule', 'severity': 'high', 'status': 'active'},
            {'id': 'nabh_1', 'standard': 'NABH', 'requirement': 'Patient identification with at least two identifiers',
             'category': 'Patient Safety', 'severity': 'high', 'status': 'active'},
            {'id': 'nabh_2', 'standard': 'NABH', 'requirement': 'Clinical documentation must be complete within 24 hours',
             'category': 'Documentation', 'severity': 'medium', 'status': 'active'},
            {'id': 'fhir_1', 'standard': 'HL7 FHIR', 'requirement': 'Data exchange must use FHIR R4 resource formats',
             'category': 'Interoperability', 'severity': 'medium', 'status': 'active'},
            {'id': 'fhir_2', 'standard': 'HL7 FHIR', 'requirement': 'Patient consent must be recorded as FHIR Consent resource',
             'category': 'Interoperability', 'severity': 'medium', 'status': 'active'},
        ]
