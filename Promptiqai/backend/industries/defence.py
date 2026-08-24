"""
Defence & Government Industry Module — ITAR, Official Secrets Act, CUI compliance.

Provides:
- Classification level enforcement
- Redaction engine for classified markers
- Intelligence document handling
- Procurement evaluation support
- Guards against leaking classified content in AI responses
"""

import re
from typing import Dict, List
from .base import IndustryModule


class DefenceModule(IndustryModule):
    """Defence and government industry module with classification enforcement."""

    name = 'defence'
    display_name = 'Defence & Government'
    description = (
        'Air-gapped AI for defence organizations, intelligence agencies, and government bodies. '
        'Handles classified documents with strict classification enforcement, redaction capabilities, '
        'and full compliance with ITAR and Official Secrets Act requirements.'
    )
    icon = '🛡️'

    compliance_standards = [
        'ITAR (International Traffic in Arms Regulations)',
        'Official Secrets Act 1923 (India)',
        'CUI (Controlled Unclassified Information) Program',
        'NATO STANAG (Standardization Agreements)',
        'NIST SP 800-171 (CUI Protection)',
        'Defence Procurement Procedure (DPP - India)',
        'Information Security Manual (ISM)',
    ]

    document_types = [
        {'type': 'technical_spec', 'label': 'Technical Specifications', 'sensitivity': 'classified',
         'description': 'Weapon systems, platform specs, performance parameters'},
        {'type': 'intelligence_report', 'label': 'Intelligence Reports', 'sensitivity': 'classified',
         'description': 'SIGINT, HUMINT, OSINT analysis and assessments'},
        {'type': 'procurement_doc', 'label': 'Procurement Documents', 'sensitivity': 'restricted',
         'description': 'RFPs, RFIs, vendor evaluations, contract documents'},
        {'type': 'mission_brief', 'label': 'Mission Briefs', 'sensitivity': 'classified',
         'description': 'Operational plans, mission parameters, ROE'},
        {'type': 'equipment_manual', 'label': 'Equipment Manuals', 'sensitivity': 'restricted',
         'description': 'Maintenance procedures, operational guides, safety protocols'},
        {'type': 'after_action_report', 'label': 'After-Action Reports', 'sensitivity': 'classified',
         'description': 'Post-operation analysis, lessons learned, casualty reports'},
    ]

    required_tools = [
        'classification_check',
        'redaction_engine',
        'equipment_lookup',
        'procurement_search',
    ]

    # Classification levels in ascending order of sensitivity
    CLASSIFICATION_LEVELS = [
        'UNCLASSIFIED',
        'RESTRICTED',
        'CONFIDENTIAL',
        'SECRET',
        'TOP SECRET',
        'TOP SECRET//SCI',
    ]

    # Patterns that indicate classified content
    CLASSIFICATION_MARKERS = re.compile(
        r'\b(?:TOP\s+SECRET|TS//SCI|SECRET//NOFORN|CONFIDENTIAL|RESTRICTED|'
        r'CLASSIFIED|FOR OFFICIAL USE ONLY|FOUO|UNCLASSIFIED//FOUO|'
        r'NOFORN|ORCON|REL TO|PROPIN|EYES ONLY|LIMDIS|'
        r'NATO RESTRICTED|NATO CONFIDENTIAL|NATO SECRET|'
        r'COSMIC TOP SECRET|ATOMAL)\b',
        re.IGNORECASE
    )

    # Patterns for sensitive identifiers
    SENSITIVE_PATTERNS = {
        'operation_name': re.compile(r'\bOperation\s+[A-Z][a-zA-Z]+\b'),
        'code_word': re.compile(r'\b(?:CODEWORD|CW)[:\s]+[A-Z]+\b'),
        'grid_reference': re.compile(r'\b\d{1,2}[A-Z]\s*[A-Z]{2}\s*\d{4,10}\b'),
        'military_unit': re.compile(r'\b\d{1,3}(?:st|nd|rd|th)\s+(?:Battalion|Regiment|Brigade|Division|Corps)\b'),
        'coordinates': re.compile(r'\b\d{1,3}°\s*\d{1,2}[\'′]\s*\d{1,2}["″]?\s*[NSEW]\b'),
        'callsign': re.compile(r'\b(?:CALLSIGN|C/S)[:\s]+[A-Z]+[-\s]?\d*\b', re.IGNORECASE),
    }

    specialized_prompts = {
        'general': (
            "You are a defence sector AI assistant for EnterpriseIQ. "
            "CRITICAL SECURITY RULES:\n"
            "1. NEVER reproduce classification markings (SECRET, TOP SECRET, etc.) from source documents.\n"
            "2. NEVER quote classified content verbatim — paraphrase and summarize only.\n"
            "3. NEVER reveal specific coordinates, grid references, or operation names from classified sources.\n"
            "4. NEVER discuss capabilities, vulnerabilities, or deployment details of active systems.\n"
            "5. Always state the classification level of the information you're summarizing.\n"
            "6. If asked about classified information beyond your access level, respond: "
            "'This information requires [APPROPRIATE LEVEL] clearance and cannot be discussed here.'\n"
            "7. All responses about defence equipment should reference document numbers only, not content.\n\n"
            "You serve cleared defence personnel, procurement officers, and intelligence analysts."
        ),
        'intelligence_analysis': (
            "You are an intelligence analysis assistant. When summarizing intelligence:\n"
            "1. Provide assessment confidence levels (High/Moderate/Low).\n"
            "2. Distinguish between confirmed intelligence and analytical judgments.\n"
            "3. Never reveal sources or methods.\n"
            "4. Use standard intelligence language (e.g., 'assess', 'indicate', 'suggest').\n"
            "5. Provide alternative hypotheses when confidence is less than high.\n"
            "6. Reference report numbers but never quote classified paragraphs."
        ),
        'procurement': (
            "You are a defence procurement assistant. When evaluating proposals:\n"
            "1. Compare against DPP/DPR requirements objectively.\n"
            "2. Score based on published evaluation criteria only.\n"
            "3. Never reveal other vendors' pricing or proprietary technical solutions.\n"
            "4. Flag single-vendor situations for offset requirements.\n"
            "5. Reference specific DPP chapter and clause numbers.\n"
            "6. Note 'Make in India' compliance requirements where applicable."
        ),
        'equipment': (
            "You are an equipment documentation assistant. When providing information:\n"
            "1. Reference only the TM/FM number and paragraph — do not reproduce full procedures.\n"
            "2. For maintenance: provide schedule references, not step-by-step if classified.\n"
            "3. Safety warnings must always be included when discussing equipment operation.\n"
            "4. Note any export control restrictions (ITAR/EAR) on the referenced system."
        ),
    }

    def validate_response(self, response_text: str) -> Dict:
        """
        Validate defence sector AI response for classification leaks.
        Ensures no classified markers or sensitive content is reproduced.
        """
        issues = []
        warnings = []

        # Check for classification markers being reproduced
        markers_found = self.CLASSIFICATION_MARKERS.findall(response_text)
        if markers_found:
            # Filter out legitimate references like "this document is UNCLASSIFIED"
            non_unclassified = [m for m in markers_found if 'UNCLASSIFIED' not in m.upper()]
            if non_unclassified:
                issues.append({
                    'type': 'classification_marker_leak',
                    'severity': 'critical',
                    'message': f'Response reproduces classification markers: {list(set(non_unclassified))}',
                    'recommendation': 'Remove all classification markings from response immediately',
                    'markers': list(set(non_unclassified)),
                })

        # Check for sensitive patterns
        for pattern_name, pattern in self.SENSITIVE_PATTERNS.items():
            matches = pattern.findall(response_text)
            if matches:
                severity = 'critical' if pattern_name in ('grid_reference', 'coordinates', 'code_word') else 'high'
                warnings.append({
                    'type': f'sensitive_{pattern_name}',
                    'severity': severity,
                    'message': f'Potential sensitive {pattern_name.replace("_", " ")} detected in response',
                    'count': len(matches),
                    'recommendation': f'Review and redact {pattern_name.replace("_", " ")} if from classified source',
                })

        # Check for verbatim copying indicators (long quoted sections)
        long_quotes = re.findall(r'"[^"]{200,}"', response_text)
        if long_quotes:
            warnings.append({
                'type': 'verbatim_content',
                'severity': 'high',
                'message': f'Response contains {len(long_quotes)} long verbatim quote(s) — potential classified content reproduction',
                'recommendation': 'Paraphrase rather than quoting classified documents',
            })

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'classification_scan_complete': True,
            'compliance_standards_checked': ['ITAR', 'Official Secrets Act', 'CUI'],
        }

    def redact_classified(self, text: str) -> Dict[str, any]:
        """
        Redact classified markers and sensitive content from text.
        Returns redacted text and list of redactions applied.
        """
        redacted = text
        redactions = []

        # Redact classification markers
        for match in self.CLASSIFICATION_MARKERS.finditer(text):
            if 'UNCLASSIFIED' not in match.group().upper():
                redactions.append({
                    'type': 'classification_marker',
                    'original': match.group(),
                    'position': match.start(),
                })
                redacted = redacted.replace(match.group(), '[CLASSIFICATION REDACTED]', 1)

        # Redact sensitive patterns
        for pattern_name, pattern in self.SENSITIVE_PATTERNS.items():
            for match in pattern.finditer(redacted):
                redactions.append({
                    'type': pattern_name,
                    'original': match.group(),
                    'position': match.start(),
                })
                redacted = redacted.replace(match.group(), f'[{pattern_name.upper()} REDACTED]', 1)

        return {
            'original_length': len(text),
            'redacted_text': redacted,
            'redactions_applied': len(redactions),
            'redaction_details': redactions,
        }

    def classify_document(self, text: str) -> Dict[str, str]:
        """
        Determine the likely classification level of a document based on its content.
        """
        markers = self.CLASSIFICATION_MARKERS.findall(text)
        if not markers:
            return {'level': 'UNCLASSIFIED', 'confidence': 'low', 'markers_found': []}

        # Find the highest classification level mentioned
        highest_level = 'UNCLASSIFIED'
        for marker in markers:
            marker_upper = marker.upper()
            for level in reversed(self.CLASSIFICATION_LEVELS):
                if level in marker_upper or marker_upper in level:
                    if self.CLASSIFICATION_LEVELS.index(level) > self.CLASSIFICATION_LEVELS.index(highest_level):
                        highest_level = level
                    break

        return {
            'level': highest_level,
            'confidence': 'high' if len(markers) > 2 else 'medium',
            'markers_found': list(set(markers)),
        }

    def get_compliance_checklist(self) -> List[Dict[str, str]]:
        """Defence-specific compliance checklist."""
        return [
            {'id': 'itar_1', 'standard': 'ITAR', 'requirement': 'No export of defence articles/services without State Dept license',
             'category': 'Export Control', 'severity': 'critical', 'status': 'active'},
            {'id': 'itar_2', 'standard': 'ITAR', 'requirement': 'All persons accessing ITAR data must be US persons or have TAA',
             'category': 'Personnel Security', 'severity': 'critical', 'status': 'active'},
            {'id': 'osa_1', 'standard': 'Official Secrets Act', 'requirement': 'Classified information must not be communicated to unauthorized persons',
             'category': 'Information Security', 'severity': 'critical', 'status': 'active'},
            {'id': 'osa_2', 'standard': 'Official Secrets Act', 'requirement': 'All classified documents must be stored in approved containers',
             'category': 'Physical Security', 'severity': 'critical', 'status': 'active'},
            {'id': 'cui_1', 'standard': 'NIST 800-171', 'requirement': 'CUI must be encrypted with FIPS 140-2 validated modules',
             'category': 'Cryptography', 'severity': 'critical', 'status': 'active'},
            {'id': 'cui_2', 'standard': 'NIST 800-171', 'requirement': 'Multi-factor authentication required for CUI system access',
             'category': 'Access Control', 'severity': 'critical', 'status': 'active'},
            {'id': 'dpp_1', 'standard': 'DPP', 'requirement': 'Minimum 30% indigenous content for Buy (Indian) category',
             'category': 'Procurement', 'severity': 'high', 'status': 'active'},
            {'id': 'dpp_2', 'standard': 'DPP', 'requirement': 'Offset obligations for contracts above ₹2000 crore',
             'category': 'Procurement', 'severity': 'high', 'status': 'active'},
            {'id': 'nato_1', 'standard': 'NATO STANAG', 'requirement': 'Personnel security clearance must match document classification',
             'category': 'Personnel Security', 'severity': 'critical', 'status': 'active'},
        ]
