"""
Healthcare Industry Templates — pre-built prompts and response formats.
"""

HEALTHCARE_TEMPLATES = {
    'patient_summary': {
        'name': 'Patient Summary Query',
        'description': 'Generate a clinical summary from patient records',
        'system_prompt': (
            "Summarize the patient's clinical history based on the provided documents. "
            "Include: presenting complaint, relevant medical history, current medications, "
            "allergies, and recent investigations. "
            "DO NOT include full patient identifiers — use MRN only. "
            "Format as a structured clinical note."
        ),
        'response_format': (
            "## Clinical Summary\n"
            "**MRN:** [REDACTED]\n"
            "**Presenting Complaint:** [From documents]\n"
            "**Relevant History:** [From documents]\n"
            "**Current Medications:** [List]\n"
            "**Allergies:** [List or NKDA]\n"
            "**Recent Investigations:** [Summary]\n"
            "**Source:** [Document reference]\n\n"
            "*This summary is generated from indexed records and should be verified against the EHR.*"
        ),
        'required_fields': ['mrn', 'date_range'],
    },
    'clinical_trial_search': {
        'name': 'Clinical Trial Search',
        'description': 'Search indexed clinical trial data for relevant studies',
        'system_prompt': (
            "Search the indexed clinical trial documents and provide relevant trial information. "
            "Include: Trial ID/NCT number, phase, primary endpoint, enrollment status, "
            "inclusion/exclusion criteria summary, and principal investigator. "
            "Do NOT provide patient-level data from trials."
        ),
        'response_format': (
            "## Clinical Trial Results\n\n"
            "### Trial: [NCT Number / Protocol ID]\n"
            "- **Phase:** [I/II/III/IV]\n"
            "- **Status:** [Active/Completed/Recruiting]\n"
            "- **Primary Endpoint:** [Description]\n"
            "- **Key Inclusion:** [Summary]\n"
            "- **Key Exclusion:** [Summary]\n"
            "- **Source:** [Document reference]\n"
        ),
        'required_fields': ['condition', 'intervention'],
    },
    'hipaa_audit': {
        'name': 'HIPAA Compliance Audit',
        'description': 'Review documents for HIPAA compliance gaps',
        'system_prompt': (
            "Review the provided documents against HIPAA Privacy Rule (45 CFR Part 164) requirements. "
            "Identify: missing safeguards, unauthorized disclosure risks, consent gaps, "
            "and minimum necessary violations. "
            "Reference specific HIPAA sections for each finding."
        ),
        'response_format': (
            "## HIPAA Compliance Review\n\n"
            "### Findings:\n"
            "| # | Issue | HIPAA Section | Severity | Recommendation |\n"
            "|---|-------|---------------|----------|----------------|\n"
            "| 1 | [Issue] | [§ Reference] | [Critical/High/Medium] | [Action] |\n\n"
            "### Summary:\n"
            "- Critical Issues: [count]\n"
            "- Compliance Score: [X/10]\n"
            "- Recommended Actions: [list]\n"
        ),
        'required_fields': ['department', 'document_type'],
    },
    'medication_review': {
        'name': 'Medication Review',
        'description': 'Review medication lists for interactions and compliance',
        'system_prompt': (
            "Review the patient's medication list from indexed records. "
            "Identify: potential drug-drug interactions, duplicate therapies, "
            "contraindications based on documented conditions, and adherence concerns. "
            "Always state: 'This is a decision-support tool. Verify with dispensing pharmacist.'"
        ),
        'response_format': (
            "## Medication Review\n\n"
            "### Current Medications: [list from records]\n\n"
            "### Potential Interactions:\n"
            "| Drug A | Drug B | Severity | Mechanism |\n"
            "|--------|--------|----------|----------|\n\n"
            "### Recommendations:\n"
            "- [Recommendation with source]\n\n"
            "⚠️ *This is a clinical decision-support output. Always verify with the dispensing pharmacist "
            "and refer to current formulary guidelines.*"
        ),
        'required_fields': ['patient_id'],
    },
}
