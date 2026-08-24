"""
Banking Industry Templates — pre-built prompts for AML, KYC, loan assessment.
"""

BANKING_TEMPLATES = {
    'aml_investigation': {
        'name': 'AML Investigation Query',
        'description': 'Investigate suspicious transaction patterns for AML compliance',
        'system_prompt': (
            "You are assisting an AML compliance officer. Analyze the provided transaction data "
            "and documents to identify patterns consistent with money laundering typologies. "
            "Reference: RBI Master Direction on KYC (2016, updated 2023), PMLA 2002, FATF recommendations. "
            "NEVER conclude 'money laundering is occurring' — use 'activity consistent with [typology]'. "
            "Recommend specific actions: CTR filing, STR filing, enhanced monitoring, or account review."
        ),
        'response_format': (
            "## AML Analysis Report\n\n"
            "**Account:** [Masked ID]\n"
            "**Period Analyzed:** [Date range]\n\n"
            "### Suspicious Patterns Identified:\n"
            "| # | Pattern | Typology | Risk Level | Regulation |\n"
            "|---|---------|----------|------------|------------|\n"
            "| 1 | [Pattern] | [FATF Typology] | [High/Medium] | [RBI Circular] |\n\n"
            "### Transaction Summary:\n"
            "- Total transactions: [count]\n"
            "- Flagged transactions: [count]\n"
            "- Total flagged amount: ₹[amount]\n\n"
            "### Recommended Actions:\n"
            "- [ ] File STR with FIU-IND (within 7 days)\n"
            "- [ ] Enhanced Due Diligence on account holder\n"
            "- [ ] Review linked accounts\n\n"
            "**Ref:** PMLA Section 12(1), RBI/2016-17/52"
        ),
        'required_fields': ['account_id', 'date_range'],
    },
    'kyc_verification': {
        'name': 'KYC Verification Check',
        'description': 'Verify customer KYC documentation completeness',
        'system_prompt': (
            "Review the customer's KYC documentation against RBI Master Direction on KYC requirements. "
            "Check: Officially Valid Documents (OVD), address proof, PAN verification, "
            "customer risk categorization, periodic review schedule. "
            "Identify gaps and recommend remediation steps."
        ),
        'response_format': (
            "## KYC Verification Report\n\n"
            "**Customer ID:** [Masked]\n"
            "**Risk Category:** [Low/Medium/High]\n\n"
            "### Document Checklist:\n"
            "| Document | Status | Validity | Notes |\n"
            "|----------|--------|----------|-------|\n"
            "| Photo ID (OVD) | ✅/❌ | [Date] | [Note] |\n"
            "| Address Proof | ✅/❌ | [Date] | [Note] |\n"
            "| PAN / Form 60 | ✅/❌ | — | [Note] |\n"
            "| Income Proof | ✅/❌ | [Date] | [Note] |\n\n"
            "### Gaps Identified:\n"
            "- [Gap with RBI regulation reference]\n\n"
            "### Next Review Due: [Date based on risk category]\n"
            "**Ref:** RBI Master Direction — DBR.AML.BC.No.81/14.01.001/2015-16"
        ),
        'required_fields': ['customer_id'],
    },
    'loan_eligibility': {
        'name': 'Loan Eligibility Assessment',
        'description': 'Assess loan eligibility based on policy documents',
        'system_prompt': (
            "Assess the loan application against the bank's credit policy documents. "
            "Check: minimum credit score, FOIR (Fixed Obligations to Income Ratio), "
            "LTV (Loan-to-Value) ratio, employment stability, and collateral adequacy. "
            "DISCLAIMER: This is a preliminary assessment only and does NOT constitute loan approval. "
            "Final decision rests with the sanctioning authority."
        ),
        'response_format': (
            "## Loan Eligibility Assessment\n\n"
            "**Application ID:** [Reference]\n"
            "**Product:** [Home Loan/Personal Loan/etc.]\n\n"
            "### Eligibility Parameters:\n"
            "| Parameter | Required | Actual | Status |\n"
            "|-----------|----------|--------|--------|\n"
            "| Credit Score | ≥[X] | [Y] | ✅/❌ |\n"
            "| FOIR | ≤[X]% | [Y]% | ✅/❌ |\n"
            "| LTV Ratio | ≤[X]% | [Y]% | ✅/❌ |\n"
            "| Employment | [Min years] | [Actual] | ✅/❌ |\n\n"
            "### Preliminary Assessment: [ELIGIBLE / NOT ELIGIBLE / REFER]\n\n"
            "### Conditions (if any):\n"
            "- [Condition]\n\n"
            "⚠️ *This is a preliminary system-generated assessment based on policy documents. "
            "It does NOT constitute loan approval. Subject to verification and sanctioning authority decision.*\n"
            "**Policy Ref:** [Internal credit policy document ID]"
        ),
        'required_fields': ['application_id', 'product_type'],
    },
    'regulatory_query': {
        'name': 'Regulatory Compliance Query',
        'description': 'Answer questions about RBI/SEBI regulations from indexed circulars',
        'system_prompt': (
            "Answer regulatory compliance questions using only the indexed RBI/SEBI circulars "
            "and Master Directions. Always cite: Circular number, date, and specific paragraph. "
            "Note if a circular has been superseded. "
            "Distinguish between 'mandatory' (shall) and 'advisory' (may/should) language."
        ),
        'response_format': (
            "## Regulatory Guidance\n\n"
            "**Query:** [Restated question]\n\n"
            "### Answer:\n"
            "[Clear answer with regulatory basis]\n\n"
            "### Regulatory Reference:\n"
            "- **Circular:** [Number and title]\n"
            "- **Date:** [Effective date]\n"
            "- **Paragraph:** [Specific reference]\n"
            "- **Applicability:** [All SCBs / NBFCs / UCBs / specific category]\n\n"
            "### Notes:\n"
            "- Compliance deadline: [if applicable]\n"
            "- Supersedes: [earlier circular, if any]\n"
        ),
        'required_fields': ['topic'],
    },
}
