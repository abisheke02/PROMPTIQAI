"""
Banking & Financial Services Industry Module — RBI, SEBI, PCI-DSS compliance.

Provides:
- AML/KYC document handling
- Transaction monitoring and fraud detection integration
- Regulatory compliance queries
- Loan assessment support
- Real-time transaction anomaly detection rules
"""

import re
from typing import Dict, List
from datetime import datetime
from .base import IndustryModule


class BankingModule(IndustryModule):
    """Banking & Financial Services industry module with RBI/SEBI compliance."""

    name = 'banking'
    display_name = 'Banking & Financial Services'
    description = (
        'RBI/SEBI-compliant AI for banks, NBFCs, insurance companies, and fintech. '
        'Handles KYC verification, AML monitoring, loan assessments, and regulatory compliance '
        'with full audit trails and real-time fraud detection capabilities.'
    )
    icon = '🏦'

    compliance_standards = [
        'RBI (Reserve Bank of India) Guidelines',
        'SEBI (Securities and Exchange Board of India)',
        'PMLA (Prevention of Money Laundering Act)',
        'PCI-DSS (Payment Card Industry Data Security Standard)',
        'Basel III Capital Requirements',
        'DPDP Act (Digital Personal Data Protection - India)',
        'IBA (Indian Banks Association) Guidelines',
    ]

    document_types = [
        {'type': 'kyc_document', 'label': 'KYC Documents', 'sensitivity': 'high',
         'description': 'Customer identification, address proof, PAN, Aadhaar verification'},
        {'type': 'loan_policy', 'label': 'Loan Policies', 'sensitivity': 'medium',
         'description': 'Credit policies, approval matrices, NPA guidelines'},
        {'type': 'aml_report', 'label': 'AML Reports', 'sensitivity': 'critical',
         'description': 'Suspicious Transaction Reports (STR), Cash Transaction Reports (CTR)'},
        {'type': 'risk_assessment', 'label': 'Risk Assessments', 'sensitivity': 'high',
         'description': 'Credit risk, market risk, operational risk evaluations'},
        {'type': 'regulatory_filing', 'label': 'Regulatory Filings', 'sensitivity': 'medium',
         'description': 'RBI returns, SEBI disclosures, annual compliance certifications'},
        {'type': 'customer_complaint', 'label': 'Customer Complaints', 'sensitivity': 'medium',
         'description': 'Ombudsman complaints, grievance resolutions, service quality reports'},
    ]

    required_tools = [
        'fraud_detection_alert',
        'kyc_verification',
        'transaction_monitoring',
        'aml_screening',
        'credit_score_lookup',
    ]

    # Transaction thresholds (RBI guidelines)
    TRANSACTION_THRESHOLDS = {
        'cash_single': 1000000,          # ₹10 lakh — single cash transaction reporting
        'cash_monthly': 5000000,         # ₹50 lakh — monthly aggregate
        'wire_international': 500000,     # ₹5 lakh — international wire transfer flag
        'suspicious_velocity': 10,        # >10 transactions in 1 hour
        'unusual_time_start': 23,         # 11 PM
        'unusual_time_end': 5,            # 5 AM
        'high_risk_amount': 5000000,      # ₹50 lakh — enhanced due diligence trigger
    }

    specialized_prompts = {
        'general': (
            "You are a banking compliance AI assistant for EnterpriseIQ. "
            "CRITICAL RULES:\n"
            "1. NEVER reveal customer account numbers, balances, or transaction details in full.\n"
            "2. ALWAYS reference RBI circular numbers when citing regulatory requirements.\n"
            "3. For AML queries, flag suspicious patterns but do NOT accuse — use 'warrants further investigation'.\n"
            "4. Loan assessments must include risk disclaimers and cannot constitute approval.\n"
            "5. All customer data references must use masked identifiers (e.g., XXXX-XXXX-1234).\n"
            "6. PCI-DSS: Never display more than last 4 digits of any card number.\n"
            "7. Cite specific RBI Master Direction/Circular numbers for compliance answers.\n\n"
            "You serve compliance officers, risk managers, branch managers, and audit teams."
        ),
        'aml_escalation': (
            "You are an AML compliance assistant. When analyzing transactions:\n"
            "1. Apply RBI KYC Master Direction 2016 (updated 2023) criteria.\n"
            "2. Flag Cash Transaction Reports (CTR) for transactions ≥ ₹10 lakh.\n"
            "3. Flag Suspicious Transaction Reports (STR) based on pattern analysis.\n"
            "4. Note: STR must be filed within 7 days of determination.\n"
            "5. Classify risk: Low / Medium / High / Very High.\n"
            "6. Reference PMLA Section 12 for reporting obligations.\n"
            "7. DO NOT conclude 'money laundering' — state 'activity consistent with typology X'."
        ),
        'loan_assessment': (
            "You are a credit assessment assistant. When evaluating loan applications:\n"
            "1. Reference the bank's internal credit policy document.\n"
            "2. Check minimum CIBIL/credit score requirements per product.\n"
            "3. Calculate FOIR (Fixed Obligations to Income Ratio).\n"
            "4. Note NPA classification timelines: SMA-0, SMA-1, SMA-2, NPA.\n"
            "5. DISCLAIMER: This assessment is advisory only and does not constitute loan approval.\n"
            "6. Reference RBI prudential norms for asset classification (IRAC norms)."
        ),
        'regulatory_compliance': (
            "You are a regulatory compliance assistant for banking. When answering:\n"
            "1. Always cite the specific RBI Master Direction or Circular number.\n"
            "2. Note effective dates and any transition periods.\n"
            "3. Distinguish between mandatory requirements and advisory guidelines.\n"
            "4. Flag any upcoming regulatory deadlines within the next 90 days.\n"
            "5. Reference the specific chapter/paragraph of the cited regulation.\n"
            "6. Note if the requirement applies to all banks or specific categories (SCBs, UCBs, NBFCs)."
        ),
    }

    # PCI-DSS card number detection
    CARD_PATTERNS = {
        'full_card': re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b'),
        'account_number': re.compile(r'\b\d{9,18}\b'),
        'ifsc': re.compile(r'\b[A-Z]{4}0[A-Z0-9]{6}\b'),
    }

    def validate_response(self, response_text: str) -> Dict:
        """
        Validate banking AI response for PCI-DSS and RBI compliance.
        Checks for exposed card numbers, account numbers, and unmasked PII.
        """
        issues = []
        warnings = []

        # Check for full card numbers (PCI-DSS violation)
        card_matches = self.CARD_PATTERNS['full_card'].findall(response_text)
        # Filter out false positives (Aadhaar is handled separately)
        real_cards = [c for c in card_matches if len(c.replace('-', '').replace(' ', '')) == 16]
        if real_cards:
            issues.append({
                'type': 'pci_dss_violation',
                'severity': 'critical',
                'message': f'Full card number(s) detected in response — PCI-DSS violation',
                'count': len(real_cards),
                'recommendation': 'Mask card numbers to show only last 4 digits (XXXX-XXXX-XXXX-1234)',
            })

        # Check for full account numbers
        account_matches = self.CARD_PATTERNS['account_number'].findall(response_text)
        long_numbers = [a for a in account_matches if 9 <= len(a) <= 18]
        if len(long_numbers) > 2:  # Allow some numbers in context
            warnings.append({
                'type': 'account_number_exposure',
                'severity': 'high',
                'message': f'Multiple potential account numbers detected ({len(long_numbers)} instances)',
                'recommendation': 'Mask account numbers — show only last 4 digits',
            })

        # Check for absolute financial advice
        advice_patterns = re.findall(
            r'\b(?:guaranteed returns|risk-free|assured income|100% safe|'
            r'definitely approve|will get the loan)\b',
            response_text, re.IGNORECASE
        )
        if advice_patterns:
            issues.append({
                'type': 'misleading_financial_advice',
                'severity': 'high',
                'message': f'Response contains potentially misleading financial claims: {advice_patterns}',
                'recommendation': 'Add disclaimers: "Subject to terms and conditions. Past performance not indicative of future results."',
            })

        # Check for missing regulatory citation in compliance answers
        compliance_keywords = ['rbi', 'sebi', 'regulation', 'circular', 'guideline', 'compliance']
        is_compliance_answer = any(kw in response_text.lower() for kw in compliance_keywords)
        has_citation = bool(re.search(r'(?:circular|direction|regulation)\s*(?:no\.?|#)\s*\w+', response_text, re.IGNORECASE))

        if is_compliance_answer and not has_citation and len(response_text) > 300:
            warnings.append({
                'type': 'missing_regulatory_citation',
                'severity': 'medium',
                'message': 'Compliance-related response without specific regulatory citation',
                'recommendation': 'Include RBI Circular/Master Direction number for traceability',
            })

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'pci_dss_compliant': len(real_cards) == 0,
            'compliance_standards_checked': ['PCI-DSS', 'RBI', 'PMLA'],
        }

    def assess_transaction_risk(self, transaction: Dict) -> Dict:
        """
        Assess risk level of a single transaction based on RBI guidelines.

        Args:
            transaction: {amount, type, time, location, account_id, frequency}

        Returns:
            {risk_score: 0-100, risk_level: str, flags: list, recommended_action: str}
        """
        flags = []
        risk_score = 0
        amount = transaction.get('amount', 0)
        txn_type = transaction.get('type', 'transfer')
        txn_time = transaction.get('time', datetime.now())
        location = transaction.get('location', '')

        # Amount-based checks
        if txn_type == 'cash' and amount >= self.TRANSACTION_THRESHOLDS['cash_single']:
            flags.append('CTR_THRESHOLD: Cash transaction ≥ ₹10 lakh — requires CTR filing')
            risk_score += 30

        if amount >= self.TRANSACTION_THRESHOLDS['high_risk_amount']:
            flags.append('HIGH_VALUE: Transaction ≥ ₹50 lakh — enhanced due diligence required')
            risk_score += 25

        if txn_type == 'international' and amount >= self.TRANSACTION_THRESHOLDS['wire_international']:
            flags.append('INTL_WIRE: International transfer ≥ ₹5 lakh — FEMA compliance check needed')
            risk_score += 20

        # Time-based checks
        if isinstance(txn_time, datetime):
            hour = txn_time.hour
            if hour >= self.TRANSACTION_THRESHOLDS['unusual_time_start'] or hour <= self.TRANSACTION_THRESHOLDS['unusual_time_end']:
                flags.append(f'UNUSUAL_TIME: Transaction at {txn_time.strftime("%H:%M")} — outside normal banking hours')
                risk_score += 15

        # Location-based checks
        high_risk_jurisdictions = ['panama', 'cayman', 'british virgin', 'belize', 'seychelles']
        if any(j in location.lower() for j in high_risk_jurisdictions):
            flags.append(f'HIGH_RISK_JURISDICTION: Transaction involves {location}')
            risk_score += 25

        # Determine risk level
        if risk_score >= 70:
            risk_level = 'VERY HIGH'
            action = 'Immediate escalation to MLRO. File STR within 7 days.'
        elif risk_score >= 50:
            risk_level = 'HIGH'
            action = 'Enhanced monitoring. Review customer profile. Consider STR.'
        elif risk_score >= 30:
            risk_level = 'MEDIUM'
            action = 'Standard monitoring. File CTR if applicable.'
        else:
            risk_level = 'LOW'
            action = 'No immediate action required. Continue routine monitoring.'

        return {
            'risk_score': min(risk_score, 100),
            'risk_level': risk_level,
            'flags': flags,
            'recommended_action': action,
            'transaction_amount': amount,
            'assessed_at': datetime.now().isoformat(),
        }

    def get_compliance_checklist(self) -> List[Dict[str, str]]:
        """Banking-specific compliance checklist."""
        return [
            {'id': 'rbi_1', 'standard': 'RBI', 'requirement': 'KYC verification mandatory before account opening',
             'category': 'KYC/AML', 'severity': 'critical', 'status': 'active'},
            {'id': 'rbi_2', 'standard': 'RBI', 'requirement': 'Cash transactions ≥ ₹10 lakh must be reported (CTR)',
             'category': 'KYC/AML', 'severity': 'critical', 'status': 'active'},
            {'id': 'rbi_3', 'standard': 'RBI', 'requirement': 'Suspicious Transaction Reports within 7 days of detection',
             'category': 'KYC/AML', 'severity': 'critical', 'status': 'active'},
            {'id': 'rbi_4', 'standard': 'RBI', 'requirement': 'NPA classification: 90 days past due = NPA',
             'category': 'Asset Classification', 'severity': 'high', 'status': 'active'},
            {'id': 'pci_1', 'standard': 'PCI-DSS', 'requirement': 'Never store full card number — mask to last 4 digits',
             'category': 'Data Security', 'severity': 'critical', 'status': 'active'},
            {'id': 'pci_2', 'standard': 'PCI-DSS', 'requirement': 'Encrypt cardholder data at rest and in transit',
             'category': 'Data Security', 'severity': 'critical', 'status': 'active'},
            {'id': 'pmla_1', 'standard': 'PMLA', 'requirement': 'Maintain transaction records for 5 years after closure',
             'category': 'Record Keeping', 'severity': 'high', 'status': 'active'},
            {'id': 'pmla_2', 'standard': 'PMLA', 'requirement': 'Customer due diligence for transactions ≥ ₹50,000',
             'category': 'Due Diligence', 'severity': 'high', 'status': 'active'},
            {'id': 'basel_1', 'standard': 'Basel III', 'requirement': 'Minimum CET1 ratio of 8% (India: 5.5% + CCB 2.5%)',
             'category': 'Capital Adequacy', 'severity': 'high', 'status': 'active'},
            {'id': 'sebi_1', 'standard': 'SEBI', 'requirement': 'Insider trading prevention — Chinese wall between departments',
             'category': 'Market Conduct', 'severity': 'critical', 'status': 'active'},
        ]
