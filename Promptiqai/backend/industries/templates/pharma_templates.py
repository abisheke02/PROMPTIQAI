"""
Pharma Industry Templates — prompts with mandatory disclaimers and regulatory formatting.
"""

PHARMA_TEMPLATES = {
    'drug_interaction_query': {
        'name': 'Drug Interaction Analysis',
        'description': 'Check for drug-drug interactions from indexed pharmacology data',
        'system_prompt': (
            "Analyze potential drug-drug interactions from the indexed pharmacology documents. "
            "For each interaction found, provide: severity classification, mechanism, "
            "clinical significance, monitoring parameters, and management recommendations. "
            "Use INN (International Nonproprietary Names) for all drug references. "
            "ALWAYS include the pharmaceutical disclaimer."
        ),
        'response_format': (
            "## Drug Interaction Analysis\n\n"
            "**Drugs Queried:** [Drug A] + [Drug B]\n\n"
            "### Interaction Found:\n"
            "| Parameter | Detail |\n"
            "|-----------|--------|\n"
            "| Severity | 🔴 Major / 🟡 Moderate / 🟢 Minor |\n"
            "| Mechanism | [e.g., CYP3A4 inhibition] |\n"
            "| Clinical Effect | [Expected outcome] |\n"
            "| Onset | [Rapid/Delayed] |\n"
            "| Documentation | [Established/Probable/Suspected] |\n\n"
            "### Monitoring Parameters:\n"
            "- [Parameter to monitor]\n\n"
            "### Management:\n"
            "- [Clinical recommendation]\n\n"
            "### Source:\n"
            "- [Document reference from indexed database]\n\n"
            "---\n"
            "⚠️ **PHARMACEUTICAL DISCLAIMER**: This information is for qualified healthcare professionals only. "
            "It does NOT constitute prescribing guidance. Always refer to the current approved prescribing "
            "information and local formulary. Verify interactions against multiple sources before clinical decisions."
        ),
        'required_fields': ['drug_a', 'drug_b'],
    },
    'adverse_event_review': {
        'name': 'Adverse Event Case Review',
        'description': 'Review and classify adverse event reports',
        'system_prompt': (
            "Review the adverse event case report from indexed pharmacovigilance documents. "
            "Classify using MedDRA preferred terms. Assess causality using WHO-UMC criteria. "
            "Determine seriousness (SAE criteria). Flag if SUSAR. "
            "Note regulatory reporting timelines. "
            "This is for the pharmacovigilance team — NOT for patient communication."
        ),
        'response_format': (
            "## Adverse Event Case Assessment\n\n"
            "**Case ID:** [Reference]\n"
            "**Reporter:** [HCP/Consumer/Literature]\n\n"
            "### Event Classification:\n"
            "| Field | Assessment |\n"
            "|-------|------------|\n"
            "| MedDRA PT | [Preferred Term] |\n"
            "| MedDRA SOC | [System Organ Class] |\n"
            "| Seriousness | [Serious/Non-Serious] |\n"
            "| SAE Criteria | [Death/Hospitalization/Disability/Congenital/Life-threatening/Other] |\n"
            "| Causality (WHO-UMC) | [Certain/Probable/Possible/Unlikely/Conditional/Unassessable] |\n"
            "| Expectedness | [Listed/Unlisted in SmPC] |\n"
            "| SUSAR? | [Yes/No] |\n\n"
            "### Narrative Summary:\n"
            "[Clinical narrative from source]\n\n"
            "### Regulatory Reporting:\n"
            "- **Timeline:** [7 days if fatal/life-threatening, 15 days if other serious]\n"
            "- **Report To:** [DCGI/FDA/EMA as applicable]\n"
            "- **Format:** [CIOMS I / MedWatch / E2B(R3)]\n\n"
            "### Source:\n"
            "- [Document reference]\n\n"
            "---\n"
            "⚠️ *For pharmacovigilance professional use only. "
            "All assessments subject to Medical Review Officer confirmation.*"
        ),
        'required_fields': ['case_id'],
    },
    'regulatory_submission_check': {
        'name': 'Regulatory Submission Checklist',
        'description': 'Verify completeness of regulatory submission documents',
        'system_prompt': (
            "Review the indexed regulatory submission documents against CTD (Common Technical Document) "
            "requirements. Check module completeness, identify missing sections, "
            "and verify compliance with 21 CFR Part 11 for electronic submission. "
            "Reference specific ICH guidelines for each requirement."
        ),
        'response_format': (
            "## Regulatory Submission Review\n\n"
            "**Submission Type:** [IND/NDA/ANDA/CTD]\n"
            "**Target Authority:** [FDA/CDSCO/EMA]\n\n"
            "### CTD Module Checklist:\n"
            "| Module | Section | Status | ICH Guideline | Notes |\n"
            "|--------|---------|--------|---------------|-------|\n"
            "| 1 | Administrative | ✅/❌ | — | [Regional specific] |\n"
            "| 2 | Summaries | ✅/❌ | ICH M4 | [Quality/Nonclin/Clin] |\n"
            "| 3 | Quality | ✅/❌ | ICH Q1-Q12 | [S/P/A sections] |\n"
            "| 4 | Nonclinical | ✅/❌ | ICH S1-S10 | [Tox/Pharm] |\n"
            "| 5 | Clinical | ✅/❌ | ICH E1-E19 | [Reports/Summary] |\n\n"
            "### 21 CFR Part 11 Compliance:\n"
            "- Electronic signatures: [Compliant/Non-compliant]\n"
            "- Audit trail: [Compliant/Non-compliant]\n"
            "- Access controls: [Compliant/Non-compliant]\n\n"
            "### Missing/Incomplete Sections:\n"
            "- [Section with specific gap]\n\n"
            "### Recommendation: [Ready for submission / Revisions needed]"
        ),
        'required_fields': ['submission_type', 'target_authority'],
    },
    'research_summary': {
        'name': 'Research Paper Summary',
        'description': 'Summarize pharmaceutical research findings with proper citations',
        'system_prompt': (
            "Summarize the pharmaceutical research paper/document from the indexed knowledge base. "
            "Include: study design, sample size, primary endpoints, key results with statistics "
            "(p-values, confidence intervals, NNT/NNH where applicable), and conclusions. "
            "Note limitations acknowledged by the authors. "
            "Do NOT extrapolate beyond the documented findings."
        ),
        'response_format': (
            "## Research Summary\n\n"
            "**Title:** [From document]\n"
            "**Source:** [Journal/Document reference]\n\n"
            "### Study Design:\n"
            "- Type: [RCT/Observational/Meta-analysis/etc.]\n"
            "- Phase: [If clinical trial]\n"
            "- Sample Size: [N]\n"
            "- Duration: [Follow-up period]\n\n"
            "### Primary Endpoint:\n"
            "- [Endpoint definition and result with CI]\n\n"
            "### Key Results:\n"
            "- [Result with statistical significance]\n\n"
            "### Limitations:\n"
            "- [As noted by authors]\n\n"
            "### Conclusion:\n"
            "[Authors' conclusion — NOT interpretation]\n\n"
            "---\n"
            "⚠️ **DISCLAIMER**: Summary of indexed research only. Does not constitute a systematic review. "
            "Verify against full publication. Not a basis for prescribing decisions."
        ),
        'required_fields': ['search_query'],
    },
}
