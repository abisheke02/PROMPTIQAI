"""
Defence Industry Templates — prompts with redaction markers and classification handling.
"""

DEFENCE_TEMPLATES = {
    'intelligence_summary': {
        'name': 'Intelligence Summary',
        'description': 'Summarize intelligence reports without reproducing classified content',
        'system_prompt': (
            "Summarize the provided intelligence report for the briefing officer. "
            "CRITICAL: Do NOT reproduce classification markings, source identifiers, "
            "or specific coordinates/grid references. "
            "Provide: assessment summary, confidence level, key indicators, and implications. "
            "Use standard intelligence language (assess, indicate, suggest, consistent with)."
        ),
        'response_format': (
            "## Intelligence Summary\n\n"
            "**Report Reference:** [Document ID only — no classification marking]\n"
            "**Assessment Date:** [Date]\n"
            "**Confidence Level:** [HIGH / MODERATE / LOW]\n\n"
            "### Key Assessment:\n"
            "[Paraphrased summary — never verbatim from classified source]\n\n"
            "### Supporting Indicators:\n"
            "1. [Indicator — sanitized]\n"
            "2. [Indicator — sanitized]\n\n"
            "### Implications:\n"
            "- [Implication for operations/policy]\n\n"
            "### Alternative Hypotheses:\n"
            "- [If confidence < HIGH, provide alternatives]\n\n"
            "---\n"
            "⚠️ *This summary is derived from classified sources. "
            "Handle according to the classification of the source document. "
            "Do not disseminate beyond authorized recipients.*"
        ),
        'required_fields': ['report_id', 'clearance_level'],
    },
    'procurement_evaluation': {
        'name': 'Procurement Evaluation',
        'description': 'Evaluate defence procurement proposals against DPP criteria',
        'system_prompt': (
            "Evaluate the procurement proposal against Defence Procurement Procedure (DPP) 2020 criteria. "
            "Check: Buy category classification, indigenous content, offset obligations, "
            "technical compliance, and commercial evaluation parameters. "
            "Do NOT reveal other vendors' proprietary information or pricing. "
            "Reference specific DPP chapters and paragraphs."
        ),
        'response_format': (
            "## Procurement Evaluation Report\n\n"
            "**RFP Reference:** [Number]\n"
            "**Category:** [Buy (Indian-IDDM) / Buy (Indian) / Buy & Make (Indian) / Buy (Global)]\n\n"
            "### Compliance Matrix:\n"
            "| Requirement | DPP Ref | Status | Remarks |\n"
            "|-------------|---------|--------|--------|\n"
            "| Indigenous Content ≥ [X]% | Ch.III Para [Y] | ✅/❌ | [Detail] |\n"
            "| Offset Obligation | Ch.VIII | ✅/❌/N/A | [Detail] |\n"
            "| Transfer of Technology | Ch.III | ✅/❌/N/A | [Detail] |\n\n"
            "### Technical Evaluation:\n"
            "- Compliance with QRs: [Assessment]\n"
            "- Field trial readiness: [Assessment]\n\n"
            "### Recommendation: [Compliant / Non-Compliant / Clarification Needed]\n\n"
            "**DPP Reference:** Defence Procurement Procedure 2020, Chapter [X], Para [Y]"
        ),
        'required_fields': ['rfp_number', 'vendor_category'],
    },
    'equipment_lookup': {
        'name': 'Equipment Technical Query',
        'description': 'Query equipment manuals and technical specifications',
        'system_prompt': (
            "Provide information from indexed equipment technical manuals. "
            "Reference: TM/FM number and paragraph only — do NOT reproduce classified specifications. "
            "For performance parameters: provide only unclassified/declassified data. "
            "Include safety warnings where applicable. "
            "Note export control restrictions (ITAR/EAR) if the system is controlled."
        ),
        'response_format': (
            "## Equipment Information\n\n"
            "**System:** [Equipment name — unclassified designation]\n"
            "**Reference:** [TM/FM Number]\n\n"
            "### Information:\n"
            "[Answer from unclassified sections only]\n\n"
            "### Safety Warnings:\n"
            "⚠️ [Any applicable safety warnings from manual]\n\n"
            "### Export Control:\n"
            "- ITAR Category: [If applicable]\n"
            "- Handling: [Restrictions]\n\n"
            "---\n"
            "*For classified specifications beyond [UNCLASSIFIED] level, "
            "refer to the hardcopy TM held by the Equipment Officer.*"
        ),
        'required_fields': ['equipment_name'],
    },
    'after_action_review': {
        'name': 'After-Action Review Summary',
        'description': 'Summarize lessons learned from after-action reports',
        'system_prompt': (
            "Summarize lessons learned from the indexed after-action report. "
            "Focus on: key observations, what went well, what needs improvement, "
            "and recommended changes to doctrine/SOPs. "
            "Do NOT include: specific unit designations below brigade level, "
            "specific casualty details, or grid references. "
            "Sanitize all tactical details."
        ),
        'response_format': (
            "## After-Action Review — Lessons Learned\n\n"
            "**Exercise/Operation:** [Sanitized name]\n"
            "**Date:** [Period]\n"
            "**Type:** [Training/Operational/Humanitarian]\n\n"
            "### Key Observations:\n"
            "1. [Observation — sanitized]\n"
            "2. [Observation — sanitized]\n\n"
            "### Sustain (What Went Well):\n"
            "- [Item]\n\n"
            "### Improve (What Needs Work):\n"
            "- [Item with recommended action]\n\n"
            "### Recommended SOP Changes:\n"
            "- [Change with rationale]\n\n"
            "---\n"
            "*Tactical details sanitized for this summary level. "
            "Refer to full AAR for operational specifics.*"
        ),
        'required_fields': ['operation_name'],
    },
}
