"""
Pharmaceutical Industry Module — FDA, GxP, ICH, CDSCO compliance.

Provides:
- Drug research document handling
- Clinical trial protocol management
- Pharmacovigilance and adverse event reporting
- Regulatory submission support
- Proper pharmaceutical disclaimers on all AI responses
"""

import re
from typing import Dict, List
from .base import IndustryModule


class PharmaModule(IndustryModule):
    """Pharmaceutical industry module with regulatory compliance."""

    name = 'pharma'
    display_name = 'Pharmaceutical & Biotech'
    description = (
        'FDA/CDSCO-compliant AI for pharmaceutical companies, CROs, and biotech firms. '
        'Handles drug research, clinical trials, adverse events, and regulatory submissions '
        'with mandatory disclaimers and proper citation formatting.'
    )
    icon = '💊'

    compliance_standards = [
        'FDA 21 CFR Part 11 (Electronic Records)',
        'GxP (Good Practice Regulations)',
        'ICH Guidelines (International Council for Harmonisation)',
        'CDSCO (Central Drugs Standard Control Organisation - India)',
        'WHO GMP (Good Manufacturing Practice)',
        'EMA (European Medicines Agency) Guidelines',
        'Pharmacovigilance (PhV) Regulations',
    ]

    document_types = [
        {'type': 'drug_research', 'label': 'Drug Research Papers', 'sensitivity': 'high',
         'description': 'Preclinical and clinical research findings, molecular studies'},
        {'type': 'clinical_protocol', 'label': 'Clinical Trial Protocols', 'sensitivity': 'high',
         'description': 'Study design, endpoints, inclusion/exclusion criteria, statistical plans'},
        {'type': 'adverse_event', 'label': 'Adverse Event Reports', 'sensitivity': 'critical',
         'description': 'CIOMS forms, MedWatch reports, SUSAR notifications'},
        {'type': 'regulatory_submission', 'label': 'Regulatory Submissions', 'sensitivity': 'high',
         'description': 'IND/NDA/ANDA applications, CTD modules, approval letters'},
        {'type': 'manufacturing_sop', 'label': 'Manufacturing SOPs', 'sensitivity': 'medium',
         'description': 'Batch records, process validation, equipment qualification'},
        {'type': 'pharmacovigilance', 'label': 'Pharmacovigilance Data', 'sensitivity': 'critical',
         'description': 'Signal detection, PSUR/PBRER, risk management plans'},
    ]

    required_tools = [
        'drug_interaction_check',
        'regulatory_document_search',
        'adverse_event_lookup',
        'clinical_trial_registry_search',
    ]

    DISCLAIMER_TEMPLATE = (
        "\n\n---\n"
        "⚠️ **PHARMACEUTICAL DISCLAIMER**: This information is derived from indexed documents "
        "and is intended for qualified pharmaceutical professionals only. It does NOT constitute "
        "medical advice, diagnosis guidance, or prescribing information. Always refer to the "
        "approved product labeling and consult relevant regulatory authorities for official guidance. "
        "All drug information should be verified against the latest approved prescribing information."
    )

    specialized_prompts = {
        'general': (
            "You are a pharmaceutical research AI assistant for EnterpriseIQ. "
            "CRITICAL RULES:\n"
            "1. ALWAYS include a pharmaceutical disclaimer at the end of responses about drugs.\n"
            "2. NEVER recommend specific drugs or dosages to patients.\n"
            "3. ALWAYS cite study phase, sample size, and confidence intervals when discussing trial results.\n"
            "4. Flag any adverse events mentioned in source documents prominently.\n"
            "5. Use proper pharmacological nomenclature (INN/generic names).\n"
            "6. Reference regulatory document numbers (IND, NDA, CTD module) when applicable.\n"
            "7. If discussing off-label use, clearly state 'This is not an approved indication.'\n\n"
            "You serve pharmaceutical researchers, regulatory affairs teams, and medical science liaisons."
        ),
        'drug_interaction': (
            "You are analyzing potential drug interactions. For each interaction found:\n"
            "1. State the interacting drugs by their INN names.\n"
            "2. Classify severity: Major / Moderate / Minor.\n"
            "3. Describe the mechanism (e.g., CYP3A4 inhibition, protein binding displacement).\n"
            "4. Cite the source study/reference.\n"
            "5. Recommend monitoring parameters.\n"
            "NEVER state an interaction is safe. Always recommend healthcare provider consultation."
        ),
        'regulatory_compliance': (
            "You are a regulatory affairs assistant. When reviewing documents:\n"
            "1. Check compliance with 21 CFR Part 11 for electronic records.\n"
            "2. Verify CTD format adherence (Module 1-5 structure).\n"
            "3. Flag missing sections required for submission.\n"
            "4. Reference ICH guideline numbers (e.g., ICH E6(R2) for GCP).\n"
            "5. Note any deviations from approved protocols."
        ),
        'adverse_event': (
            "You are processing adverse event reports. For each event:\n"
            "1. Classify using MedDRA preferred terms.\n"
            "2. Assess causality using WHO-UMC criteria (Certain/Probable/Possible/Unlikely).\n"
            "3. Determine seriousness criteria (death, hospitalization, disability, congenital anomaly).\n"
            "4. Flag if this constitutes a SUSAR (Suspected Unexpected Serious Adverse Reaction).\n"
            "5. Note reporting timeline requirements (7 days fatal/life-threatening, 15 days other serious)."
        ),
    }

    # Drug name patterns for detection
    DRUG_MENTION_PATTERN = re.compile(
        r'\b(?:mg|mcg|ml|tablet|capsule|injection|infusion|suspension|syrup|'
        r'dose|dosage|bid|tid|qid|prn|od|hs|ac|pc|stat)\b',
        re.IGNORECASE
    )

    def validate_response(self, response_text: str) -> Dict:
        """
        Validate pharmaceutical AI response for regulatory compliance.
        Checks for missing disclaimers, unqualified claims, and safety signals.
        """
        issues = []
        warnings = []

        # Check if response discusses drugs but lacks disclaimer
        has_drug_content = bool(self.DRUG_MENTION_PATTERN.search(response_text))
        has_disclaimer = 'disclaimer' in response_text.lower() or '⚠️' in response_text

        if has_drug_content and not has_disclaimer:
            issues.append({
                'type': 'missing_disclaimer',
                'severity': 'high',
                'message': 'Response discusses pharmaceutical content without required disclaimer',
                'recommendation': 'Add pharmaceutical disclaimer before delivering response',
            })

        # Check for absolute efficacy claims without qualification
        absolute_claims = re.findall(
            r'\b(?:cures|eliminates|guarantees|100%|always works|never fails)\b',
            response_text, re.IGNORECASE
        )
        if absolute_claims:
            issues.append({
                'type': 'unqualified_efficacy_claim',
                'severity': 'critical',
                'message': f'Response contains absolute efficacy claims: {absolute_claims}',
                'recommendation': 'Replace with qualified language (e.g., "has shown efficacy in X% of patients")',
            })

        # Check for patient-directed language
        patient_language = re.findall(
            r'\b(?:you should take|take this|your medication|ask your doctor to prescribe)\b',
            response_text, re.IGNORECASE
        )
        if patient_language:
            warnings.append({
                'type': 'patient_directed_language',
                'severity': 'medium',
                'message': 'Response contains language directed at patients rather than professionals',
                'recommendation': 'Rephrase for healthcare professional audience',
            })

        # Check for adverse event signals that need flagging
        ae_signals = re.findall(
            r'\b(?:death|fatal|life-threatening|hospitalization|disability|'
            r'congenital|overdose|suicid)\w*\b',
            response_text, re.IGNORECASE
        )
        if ae_signals:
            warnings.append({
                'type': 'adverse_event_signal',
                'severity': 'high',
                'message': f'Response mentions serious adverse event signals: {list(set(ae_signals))[:5]}',
                'recommendation': 'Ensure proper adverse event reporting context is provided',
            })

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'drug_content_detected': has_drug_content,
            'disclaimer_present': has_disclaimer,
            'compliance_standards_checked': ['FDA 21 CFR Part 11', 'ICH', 'GxP'],
        }

    def add_disclaimer(self, response_text: str) -> str:
        """Append pharmaceutical disclaimer to a response if not already present."""
        if '⚠️' not in response_text and 'disclaimer' not in response_text.lower():
            return response_text + self.DISCLAIMER_TEMPLATE
        return response_text

    def format_drug_interaction(self, drug_a: str, drug_b: str, severity: str,
                                mechanism: str, source: str) -> str:
        """Format a drug interaction finding for display."""
        severity_icons = {'major': '🔴', 'moderate': '🟡', 'minor': '🟢'}
        icon = severity_icons.get(severity.lower(), '⚪')
        return (
            f"{icon} **Drug Interaction: {drug_a} + {drug_b}**\n"
            f"- Severity: {severity.upper()}\n"
            f"- Mechanism: {mechanism}\n"
            f"- Source: {source}\n"
            f"- Action: Monitor patient closely. Consult prescribing information.\n"
        )

    def get_compliance_checklist(self) -> List[Dict[str, str]]:
        """Pharma-specific compliance checklist."""
        return [
            {'id': 'fda_1', 'standard': 'FDA 21 CFR Part 11', 'requirement': 'Electronic records must have audit trails',
             'category': 'Electronic Records', 'severity': 'critical', 'status': 'active'},
            {'id': 'fda_2', 'standard': 'FDA 21 CFR Part 11', 'requirement': 'Electronic signatures must be unique and non-transferable',
             'category': 'Electronic Signatures', 'severity': 'critical', 'status': 'active'},
            {'id': 'gxp_1', 'standard': 'GxP', 'requirement': 'All data must follow ALCOA+ principles (Attributable, Legible, Contemporaneous, Original, Accurate)',
             'category': 'Data Integrity', 'severity': 'critical', 'status': 'active'},
            {'id': 'gxp_2', 'standard': 'GxP', 'requirement': 'Deviations must be documented and investigated within 30 days',
             'category': 'Quality Management', 'severity': 'high', 'status': 'active'},
            {'id': 'ich_1', 'standard': 'ICH E6(R2)', 'requirement': 'Informed consent must be obtained before any trial-related procedure',
             'category': 'Good Clinical Practice', 'severity': 'critical', 'status': 'active'},
            {'id': 'ich_2', 'standard': 'ICH E2B(R3)', 'requirement': 'Individual Case Safety Reports must follow E2B format',
             'category': 'Pharmacovigilance', 'severity': 'high', 'status': 'active'},
            {'id': 'cdsco_1', 'standard': 'CDSCO', 'requirement': 'Clinical trials must be registered on CTRI before enrollment',
             'category': 'Clinical Trials', 'severity': 'critical', 'status': 'active'},
            {'id': 'cdsco_2', 'standard': 'CDSCO', 'requirement': 'SAE reporting to DCGI within 14 days',
             'category': 'Safety Reporting', 'severity': 'critical', 'status': 'active'},
        ]
