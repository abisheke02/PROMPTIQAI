"""
RBI FREE AI Framework Compliance Mapping for EnterpriseIQ.

Maps platform capabilities to the 7 Sutras of the RBI FREE AI Framework (2026).
Generates compliance reports showing coverage, gaps, evidence, and remediation roadmap.

The FREE AI Framework establishes guiding principles for responsible AI adoption
in the Indian financial sector. Every requirement below is mapped to specific
EnterpriseIQ source files and features.

Usage:
    from industries.rbi_free_ai import generate_compliance_report, generate_compliance_pdf
    report = generate_compliance_report()
    pdf_bytes = generate_compliance_pdf()
"""

from datetime import datetime
from typing import Dict, List, Optional


# ── FREE AI Framework — 7 Sutras with Requirement-Level Mapping ─────────

FREE_AI_SUTRAS = {

    # ── SUTRA 1: FAIRNESS ────────────────────────────────────────────────
    'fairness': {
        'name': 'Fairness',
        'sutra_number': 1,
        'description': (
            'AI systems must not discriminate on the basis of caste, gender, religion, '
            'geography, or socio-economic status. Bias testing is mandatory before deployment '
            'and at regular intervals thereafter.'
        ),
        'rbi_reference': 'FREE AI Framework 2026, Sutra 1 — Fairness & Non-Discrimination',
        'requirements': [
            {
                'id': 'F-01',
                'requirement': 'AI outputs must not contain discriminatory bias',
                'category': 'mandatory',
                'severity': 'critical',
                'enterpriseiq_feature': (
                    'Grounded RAG architecture — answers are sourced ONLY from uploaded '
                    'documents, not from biased LLM training data. The strict system prompt '
                    'prevents the model from using general knowledge.'
                ),
                'evidence': [
                    'rag/prompt.py — "Answer using ONLY the source documents below"',
                    'rag/prompt.py — "Do NOT guess or use general knowledge outside the documents"',
                ],
                'status': 'met',
                'notes': (
                    'RAG architecture inherently limits bias to the document corpus itself. '
                    'Bias in source documents is the customer\'s responsibility to audit. '
                    'EnterpriseIQ provides the audit trail to enable such reviews.'
                ),
            },
            {
                'id': 'F-02',
                'requirement': 'Regular bias auditing of AI model outputs',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Complete audit log of every query and response, exportable as CSV '
                    'for offline bias analysis. History endpoint supports role-based scoping.'
                ),
                'evidence': [
                    'db/audit.py — log_query(user_id, question, doc_ids) captures every interaction',
                    'main.py — GET /history returns full audit trail with CSV export',
                    'frontend/src/pages/History.jsx — searchable audit table with export button',
                ],
                'status': 'partial',
                'gap': (
                    'No automated bias testing toolkit. Manual audit via /history CSV export '
                    'is functional but requires human analysis. No scheduled bias sampling.'
                ),
                'remediation': (
                    'Build a bias detection tool that: (1) samples N queries from audit log weekly, '
                    '(2) checks for demographic disparities in response quality/tone, '
                    '(3) generates a bias audit report. Target: Phase 9.'
                ),
                'remediation_effort': '2 weeks',
                'remediation_priority': 'medium',
            },
            {
                'id': 'F-03',
                'requirement': 'Equal access to AI tools across user segments',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'RBAC system ensures access is role-based (analyst/manager/admin), '
                    'not identity-based. No per-user feature gating beyond role permissions.'
                ),
                'evidence': [
                    'auth — 3 roles: analyst, manager, admin with defined permissions',
                    'main.py — get_current_user() extracts role from JWT, not user identity',
                    'industries/router.py — all endpoints check role, not user demographics',
                ],
                'status': 'met',
            },
            {
                'id': 'F-04',
                'requirement': 'Pre-deployment bias testing for new AI models',
                'category': 'recommended',
                'severity': 'medium',
                'enterpriseiq_feature': (
                    'LLM Judge module evaluates answer quality post-generation. '
                    'Can be extended with bias-specific evaluation prompts.'
                ),
                'evidence': [
                    'rag/judge.py — evaluates sourced/complete/confidence for every answer',
                ],
                'status': 'partial',
                'gap': (
                    'Judge evaluates factual quality only — no explicit bias dimensions '
                    '(gender, religion, caste, geography) in the evaluation prompt.'
                ),
                'remediation': (
                    'Extend judge.py with a bias evaluation dimension: add demographic '
                    'fairness checks to JUDGE_PROMPT. Run on a benchmark dataset before '
                    'model upgrades.'
                ),
                'remediation_effort': '3 days',
                'remediation_priority': 'medium',
            },
        ],
    },

    # ── SUTRA 2: RELIABILITY ─────────────────────────────────────────────
    'reliability': {
        'name': 'Reliability',
        'sutra_number': 2,
        'description': (
            'AI outputs must be consistent, reproducible, and accompanied by fail-safe '
            'mechanisms. Systems must degrade gracefully and never produce confident-sounding '
            'nonsense when uncertain.'
        ),
        'rbi_reference': 'FREE AI Framework 2026, Sutra 2 — Reliability & Robustness',
        'requirements': [
            {
                'id': 'R-01',
                'requirement': 'Consistent outputs for the same input under same conditions',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Low temperature (0.1) in Llama3 generation minimises randomness. '
                    'Same query + same document corpus = near-identical response.'
                ),
                'evidence': [
                    "rag/generator.py — options: {'temperature': 0.1}",
                    'rag/retriever.py — deterministic KNN search (no random sampling)',
                ],
                'status': 'met',
            },
            {
                'id': 'R-02',
                'requirement': 'Graceful fail-safe when AI cannot answer',
                'category': 'mandatory',
                'severity': 'critical',
                'enterpriseiq_feature': (
                    'Strict fallback instruction in system prompt: "If the answer is not in '
                    'the documents, say exactly: This information is not available in the '
                    'current knowledge base." LLM is explicitly told not to guess.'
                ),
                'evidence': [
                    'rag/prompt.py — explicit "Do NOT guess" instruction',
                    'rag/prompt.py — exact fallback wording prescribed',
                    'rag/generator.py — ConnectionError yields explicit error message',
                ],
                'status': 'met',
            },
            {
                'id': 'R-03',
                'requirement': 'System availability with recovery procedures',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Docker Compose with health checks and "restart: unless-stopped" '
                    'for all services. Backend, Elasticsearch, and Postgres all have '
                    'configured healthchecks with retry logic.'
                ),
                'evidence': [
                    'docker-compose.yml — restart: unless-stopped on all services',
                    'docker-compose.yml — healthcheck with interval/timeout/retries on Postgres, ES, Backend',
                    'start-native.ps1 — native startup with port validation',
                ],
                'status': 'partial',
                'gap': (
                    'Single-node Elasticsearch (yellow health status). No automated backup '
                    'or disaster recovery procedures. Manual restart required after server reboot.'
                ),
                'remediation': (
                    'Phase 8 deliverables: (1) Multi-node ES cluster (3 nodes, green status), '
                    '(2) Postgres WAL archiving + ES snapshot scripts, '
                    '(3) Automated recovery via systemd/Windows services.'
                ),
                'remediation_effort': '2 weeks',
                'remediation_priority': 'high',
            },
            {
                'id': 'R-04',
                'requirement': 'Answer confidence scoring',
                'category': 'recommended',
                'severity': 'medium',
                'enterpriseiq_feature': (
                    'LLM Judge provides 0-100 confidence score for every generated answer. '
                    'Answers with low confidence are flagged for human review.'
                ),
                'evidence': [
                    'rag/judge.py — judge() returns {confidence: 0-100, flag: true/false}',
                    'rag/judge.py — flag=True triggers human review recommendation',
                ],
                'status': 'met',
            },
        ],
    },

    # ── SUTRA 3: EXPLAINABILITY ──────────────────────────────────────────
    'explainability': {
        'name': 'Explainability',
        'sutra_number': 3,
        'description': (
            'AI decisions must be interpretable by humans. Every AI output must cite its '
            'sources. A complete, immutable audit trail of all AI interactions is required.'
        ),
        'rbi_reference': 'FREE AI Framework 2026, Sutra 3 — Explainability & Interpretability',
        'requirements': [
            {
                'id': 'E-01',
                'requirement': 'Cite source documents for every AI response',
                'category': 'mandatory',
                'severity': 'critical',
                'enterpriseiq_feature': (
                    'RAG pipeline returns source document IDs and semantic similarity scores '
                    'with every answer. Frontend displays citations below each response.'
                ),
                'evidence': [
                    'rag/pipeline.py — returns sources: [{doc_id, dept, score}] alongside answer',
                    'rag/prompt.py — "Cite which Source number you used"',
                    'main.py — /query streams sources as first JSON line',
                    'frontend/src/pages/Chat.jsx — renders source citations',
                ],
                'status': 'met',
            },
            {
                'id': 'E-02',
                'requirement': 'Immutable audit trail of all AI interactions',
                'category': 'mandatory',
                'severity': 'critical',
                'enterpriseiq_feature': (
                    'PostgreSQL audit_log table records every query with: user_id, question, '
                    'source doc_ids, and timestamp. Records are append-only. '
                    'CSV export available for compliance officers.'
                ),
                'evidence': [
                    'db/audit.py — log_query(user_id, question, doc_ids)',
                    'db/audit.py — get_history(user_id, role) with role-based scoping',
                    'main.py — log_query() called on every /query request',
                    'db/init.sql — audit_log table with timestamp default',
                ],
                'status': 'met',
            },
            {
                'id': 'E-03',
                'requirement': 'Explain why a specific answer was generated',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Source documents displayed alongside answer with relevance scores. '
                    'Users can see exactly which document chunks the answer was derived from. '
                    'Re-ranker scoring shows relative importance of each source.'
                ),
                'evidence': [
                    'frontend/src/pages/Chat.jsx — displays source doc_ids and departments',
                    'rag/reranker.py — final_score = 0.7*vector + 0.3*keyword with doc_type boost',
                    'rag/retriever.py — ES KNN returns score per hit',
                ],
                'status': 'met',
            },
            {
                'id': 'E-04',
                'requirement': 'Search and retrieve historical AI interactions',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Full query history searchable by user, date range, and keyword. '
                    'Managers and admins can view all users\' history. '
                    'Exportable as CSV for regulatory submissions.'
                ),
                'evidence': [
                    'main.py — GET /history with role-based filtering',
                    'frontend/src/pages/History.jsx — search, filter, CSV export',
                    'aml_report.py — generates AML-specific audit reports from audit_log',
                ],
                'status': 'met',
            },
        ],
    },

    # ── SUTRA 4: ETHICS ──────────────────────────────────────────────────
    'ethics': {
        'name': 'Ethics',
        'sutra_number': 4,
        'description': (
            'Human oversight is mandatory for all AI-assisted financial decisions. '
            'AI must not make autonomous decisions that materially affect customers. '
            'Clear disclaimers must accompany all AI-generated advice.'
        ),
        'rbi_reference': 'FREE AI Framework 2026, Sutra 4 — Ethics & Human Oversight',
        'requirements': [
            {
                'id': 'ET-01',
                'requirement': 'AI must NOT make autonomous financial decisions',
                'category': 'mandatory',
                'severity': 'critical',
                'enterpriseiq_feature': (
                    'Platform is strictly advisory — explicit disclaimers in all '
                    'banking-specific prompts. Loan assessment prompt includes: '
                    '"This assessment is advisory only and does not constitute loan approval."'
                ),
                'evidence': [
                    'industries/banking.py — loan_assessment prompt: "advisory only, does not constitute loan approval"',
                    'industries/templates/banking_templates.py — loan_eligibility: "does NOT constitute loan approval"',
                    'industries/banking.py — aml_escalation: "DO NOT conclude money laundering"',
                ],
                'status': 'met',
            },
            {
                'id': 'ET-02',
                'requirement': 'Human-in-the-loop for all high-impact actions',
                'category': 'mandatory',
                'severity': 'critical',
                'enterpriseiq_feature': (
                    'All agent executions require explicit human trigger. No agent runs '
                    'autonomously without user initiation. Workflow scheduler requires '
                    'admin setup and can be paused/cancelled.'
                ),
                'evidence': [
                    'agents/router.py — POST /agents/{id}/execute requires authenticated user',
                    'workflows/router.py — manual trigger endpoint, admin-only schedule creation',
                    'workflows/scheduler.py — schedules can be paused, modified, or deleted',
                ],
                'status': 'met',
            },
            {
                'id': 'ET-03',
                'requirement': 'Clear disclaimers on all AI-generated financial advice',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Banking module validates responses for misleading financial claims. '
                    'Patterns like "guaranteed returns", "risk-free", "will get the loan" '
                    'are flagged and blocked.'
                ),
                'evidence': [
                    'industries/banking.py — validate_response() checks for misleading_financial_advice',
                    'industries/banking.py — regex: "guaranteed returns|risk-free|assured income|100% safe"',
                    'industries/templates/banking_templates.py — all templates include disclaimer text',
                ],
                'status': 'met',
            },
            {
                'id': 'ET-04',
                'requirement': 'Ethical review governance for AI deployment changes',
                'category': 'recommended',
                'severity': 'medium',
                'enterpriseiq_feature': (
                    'Admin-only access to model configuration, prompt changes, and '
                    'industry module settings. Audit log tracks settings changes.'
                ),
                'evidence': [
                    'main.py — require_admin() decorator on /settings, /users',
                    'industries/router.py — PUT /banking/fraud-config requires admin role',
                ],
                'status': 'met',
                'notes': (
                    'Technical controls are in place. Formal ethical review committee '
                    'is a customer organizational responsibility, not a platform feature.'
                ),
            },
        ],
    },

    # ── SUTRA 5: ENVIRONMENTAL & SOCIAL RESPONSIBILITY ───────────────────
    'environmental_social': {
        'name': 'Environmental & Social Responsibility',
        'sutra_number': 5,
        'description': (
            'AI systems must be compute-efficient. Organisations should assess the '
            'environmental footprint and societal impact of AI deployments.'
        ),
        'rbi_reference': 'FREE AI Framework 2026, Sutra 5 — Environmental & Social Responsibility',
        'requirements': [
            {
                'id': 'ES-01',
                'requirement': 'Energy-efficient AI compute',
                'category': 'recommended',
                'severity': 'medium',
                'enterpriseiq_feature': (
                    'CPU-only inference with Llama3-8B — no GPU required. '
                    'Nomic-embed-text embedding model is lightweight (768 dims). '
                    'Order of magnitude lower energy consumption than cloud GPU inference.'
                ),
                'evidence': [
                    'docker-compose.yml — Ollama runs without GPU device mapping',
                    'rag/retriever.py — nomic-embed-text (768 dims, lightweight)',
                    'rag/generator.py — Llama3-8B via Ollama, CPU-compatible',
                ],
                'status': 'met',
                'notes': (
                    'EnterpriseIQ is designed to run on commodity hardware. '
                    'A 16-vCPU server consumes ~200W vs ~600W+ for GPU inference servers.'
                ),
            },
            {
                'id': 'ES-02',
                'requirement': 'Compute resource monitoring and optimisation',
                'category': 'recommended',
                'severity': 'low',
                'enterpriseiq_feature': (
                    'Operations monitoring module tracks system health, memory usage, '
                    'and service status. Prometheus-compatible metrics endpoint.'
                ),
                'evidence': [
                    'operations/router.py — health monitoring endpoints',
                    'operations/collector.py — periodic metrics collection',
                    'main.py — GET /health + GET /stats with service health tiles',
                ],
                'status': 'met',
            },
            {
                'id': 'ES-03',
                'requirement': 'Societal impact assessment of AI deployment',
                'category': 'recommended',
                'severity': 'low',
                'enterpriseiq_feature': 'N/A — customer organisational responsibility',
                'evidence': [],
                'status': 'not_applicable',
                'notes': (
                    'Impact assessment is an organisational governance process, '
                    'not a platform feature. EnterpriseIQ provides the tools (audit trail, '
                    'compliance checklists) to support such assessments.'
                ),
            },
        ],
    },

    # ── SUTRA 6: ACCOUNTABILITY ──────────────────────────────────────────
    'accountability': {
        'name': 'Accountability',
        'sutra_number': 6,
        'description': (
            'Clear ownership of AI decisions with a designated responsible officer. '
            'Every AI-assisted decision must be traceable to an individual user.'
        ),
        'rbi_reference': 'FREE AI Framework 2026, Sutra 6 — Accountability & Governance',
        'requirements': [
            {
                'id': 'AC-01',
                'requirement': 'Designated AI responsibility officer (CAIO/MLRO)',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Admin role has full platform control — maps to Chief AI Officer / '
                    'ML Responsible Officer. Admin can manage users, configure models, '
                    'review all audit logs, and modify compliance settings.'
                ),
                'evidence': [
                    'main.py — admin role: user management, settings, sync, full audit access',
                    'auth — JWT payload embeds role for every API call',
                    'identity/router.py — identity management (bulk import, groups)',
                ],
                'status': 'met',
            },
            {
                'id': 'AC-02',
                'requirement': 'Every AI interaction traceable to an authenticated user',
                'category': 'mandatory',
                'severity': 'critical',
                'enterpriseiq_feature': (
                    'JWT authentication on every API call. Audit log records user_id '
                    'with every query. No anonymous AI interactions possible.'
                ),
                'evidence': [
                    'main.py — get_current_user() required on /query endpoint',
                    'db/audit.py — log_query(user_id, question, doc_ids)',
                    'main.py — POST /auth/login issues JWT with user identity',
                ],
                'status': 'met',
            },
            {
                'id': 'AC-03',
                'requirement': 'Role-based access control with principle of least privilege',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Three-tier RBAC: analyst (query + own history), '
                    'manager (+ upload + all history), admin (+ user management + settings). '
                    'Each tier has strictly scoped permissions.'
                ),
                'evidence': [
                    'main.py — require_admin(), require_admin_or_manager() decorators',
                    'main.py — /history scoped by role (analysts see own queries only)',
                    'frontend — UI hides admin-only pages for non-admin users',
                ],
                'status': 'met',
            },
            {
                'id': 'AC-04',
                'requirement': 'Multi-tenant isolation for shared deployments',
                'category': 'recommended',
                'severity': 'medium',
                'enterpriseiq_feature': (
                    'Multi-tenant workspace support with per-tenant SSO configuration. '
                    'Tenant middleware isolates data between tenants.'
                ),
                'evidence': [
                    'tenants/router.py — full tenant CRUD API',
                    'tenants/middleware.py — tenant isolation middleware',
                    'tenants/models.py — per-tenant configuration storage',
                ],
                'status': 'met',
            },
        ],
    },

    # ── SUTRA 7: TRANSPARENCY ────────────────────────────────────────────
    'transparency': {
        'name': 'Transparency',
        'sutra_number': 7,
        'description': (
            'AI use must be disclosed to customers. Model capabilities, limitations, '
            'and data processing methods must be documented.'
        ),
        'rbi_reference': 'FREE AI Framework 2026, Sutra 7 — Transparency & Disclosure',
        'requirements': [
            {
                'id': 'T-01',
                'requirement': 'Disclose AI use to end users',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Platform is explicitly branded as an "AI assistant". '
                    'Every response is clearly AI-generated — no impersonation of human agents.'
                ),
                'evidence': [
                    'frontend — "EnterpriseIQ" branding with AI assistant labeling',
                    'rag/prompt.py — "You are EnterpriseIQ, a secure enterprise AI assistant"',
                    'frontend/src/pages/Chat.jsx — AI avatar/label on responses',
                ],
                'status': 'met',
            },
            {
                'id': 'T-02',
                'requirement': 'Document AI model capabilities and limitations',
                'category': 'mandatory',
                'severity': 'high',
                'enterpriseiq_feature': (
                    'Architecture documentation describes the Llama3 model, RAG pipeline, '
                    'and system limitations. Team presentation includes technical details.'
                ),
                'evidence': [
                    'docs/architecture.md — system architecture documentation',
                    'docs/TEAM_PRESENTATION.md — technical slides including model details',
                    'docs/product-brief.md — product capabilities overview',
                ],
                'status': 'partial',
                'gap': (
                    'No formal MODEL CARD documenting: model size, training data provenance, '
                    'known limitations, failure modes, and intended use. '
                    'Existing docs are internal — not customer-facing.'
                ),
                'remediation': (
                    'Create a formal MODEL_CARD.md following ML Model Card best practices. '
                    'Include: model identity (Llama3-8B), intended use, limitations, '
                    'evaluation results, and ethical considerations. '
                    'Make available as a downloadable document from the Settings page.'
                ),
                'remediation_effort': '3 days',
                'remediation_priority': 'medium',
            },
            {
                'id': 'T-03',
                'requirement': 'Data processing transparency — disclose how data is handled',
                'category': 'mandatory',
                'severity': 'critical',
                'enterpriseiq_feature': (
                    'Air-gapped architecture — all data processing happens on-premise. '
                    'No data leaves the deployment. No external API calls in the query path. '
                    'This is the core value proposition and is verifiable by the customer.'
                ),
                'evidence': [
                    'docker-compose.yml — all services are local (Ollama, ES, Postgres)',
                    'rag/retriever.py — calls local Elasticsearch only',
                    'rag/generator.py — calls local Ollama only',
                    'No external API URLs in any query-path code',
                ],
                'status': 'met',
            },
            {
                'id': 'T-04',
                'requirement': 'Customer data inventory and retention policy',
                'category': 'recommended',
                'severity': 'medium',
                'enterpriseiq_feature': (
                    'All data stored in local PostgreSQL and Elasticsearch with '
                    'customer-controlled retention. Admin can manage document lifecycle.'
                ),
                'evidence': [
                    'db/init.sql — schema defines all stored data types',
                    'main.py — DELETE endpoints for documents, users',
                    'Settings page — white-label configuration including data management',
                ],
                'status': 'met',
                'notes': (
                    'Formal data retention policy document should be provided per-deployment. '
                    'Platform supports the technical controls; policy is customer-defined.'
                ),
            },
        ],
    },
}


# ── Report Generation ────────────────────────────────────────────────────

def generate_compliance_report(customer_name: str = 'Your Organisation') -> Dict:
    """
    Generate the full FREE AI Framework compliance mapping report.

    Returns structured data suitable for:
    - API JSON response
    - PDF rendering
    - Frontend dashboard

    Scoring:
    - met = 100% contribution
    - partial = 50% contribution
    - not_met = 0% contribution
    - not_applicable = excluded from scoring denominator
    """
    report = {
        'title': 'RBI FREE AI Framework — Compliance Mapping Report',
        'subtitle': f'Generated for {customer_name}',
        'platform': 'EnterpriseIQ v1.0',
        'framework': 'RBI FREE AI Framework (7 Sutras) — 2026',
        'generated_at': datetime.now().isoformat(),
        'generated_date': datetime.now().strftime('%B %d, %Y'),
        'summary': {},
        'sutras': {},
        'overall_score': 0,
        'gaps': [],
        'remediations': [],
    }

    total_req = 0
    total_met = 0
    total_partial = 0
    total_not_met = 0
    total_na = 0

    for sutra_id, sutra in FREE_AI_SUTRAS.items():
        reqs = sutra['requirements']
        met = sum(1 for r in reqs if r['status'] == 'met')
        partial = sum(1 for r in reqs if r['status'] == 'partial')
        not_met = sum(1 for r in reqs if r['status'] == 'not_met')
        na = sum(1 for r in reqs if r['status'] == 'not_applicable')

        applicable = len(reqs) - na
        score = round((met + partial * 0.5) / applicable * 100) if applicable > 0 else 100

        report['sutras'][sutra_id] = {
            'name': sutra['name'],
            'sutra_number': sutra['sutra_number'],
            'description': sutra['description'],
            'rbi_reference': sutra['rbi_reference'],
            'score': score,
            'total_requirements': len(reqs),
            'met': met,
            'partial': partial,
            'not_met': not_met,
            'not_applicable': na,
            'requirements': reqs,
        }

        total_req += len(reqs)
        total_met += met
        total_partial += partial
        total_not_met += not_met
        total_na += na

        # Collect gaps and remediations
        for r in reqs:
            if r.get('gap'):
                report['gaps'].append({
                    'sutra': sutra['name'],
                    'sutra_number': sutra['sutra_number'],
                    'requirement_id': r['id'],
                    'requirement': r['requirement'],
                    'severity': r['severity'],
                    'gap': r['gap'],
                })
            if r.get('remediation'):
                report['remediations'].append({
                    'sutra': sutra['name'],
                    'sutra_number': sutra['sutra_number'],
                    'requirement_id': r['id'],
                    'requirement': r['requirement'],
                    'remediation': r['remediation'],
                    'effort': r.get('remediation_effort', 'TBD'),
                    'priority': r.get('remediation_priority', 'medium'),
                })

    applicable_total = total_req - total_na
    report['overall_score'] = round(
        (total_met + total_partial * 0.5) / applicable_total * 100
    ) if applicable_total > 0 else 100

    report['summary'] = {
        'total_requirements': total_req,
        'met': total_met,
        'partial': total_partial,
        'not_met': total_not_met,
        'not_applicable': total_na,
        'applicable': applicable_total,
        'overall_score': report['overall_score'],
        'total_gaps': len(report['gaps']),
        'total_remediations': len(report['remediations']),
        'verdict': _get_verdict(report['overall_score']),
    }

    return report


def generate_compliance_summary() -> Dict:
    """Quick score overview for dashboard widgets."""
    report = generate_compliance_report()
    return {
        'overall_score': report['overall_score'],
        'verdict': report['summary']['verdict'],
        'sutras': {
            sid: {
                'name': s['name'],
                'sutra_number': s['sutra_number'],
                'score': s['score'],
                'met': s['met'],
                'partial': s['partial'],
                'not_met': s['not_met'],
                'total': s['total_requirements'],
            }
            for sid, s in report['sutras'].items()
        },
        'total_gaps': report['summary']['total_gaps'],
        'generated_at': report['generated_at'],
    }


def _get_verdict(score: int) -> str:
    """Human-readable verdict based on overall score."""
    if score >= 90:
        return 'Substantially Compliant'
    elif score >= 75:
        return 'Largely Compliant — minor gaps identified'
    elif score >= 50:
        return 'Partially Compliant — significant gaps require remediation'
    else:
        return 'Non-Compliant — major remediation required'


# ── PDF Report Generation ────────────────────────────────────────────────

def generate_compliance_pdf(customer_name: str = 'Your Organisation') -> bytes:
    """
    Generate a branded PDF compliance report using reportlab.

    Structure:
    1. Cover page with EnterpriseIQ branding
    2. Executive summary with overall score
    3. Per-sutra detail pages with requirement tables
    4. Gap analysis section
    5. Remediation roadmap
    6. Appendix: evidence references
    """
    from io import BytesIO

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import mm, cm
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            PageBreak, HRFlowable
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    except ImportError:
        raise ImportError(
            'reportlab is required for PDF generation. '
            'Install with: pip install reportlab>=4.0.0'
        )

    report = generate_compliance_report(customer_name)

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
    )

    # ── Styles ──
    styles = getSampleStyleSheet()

    style_title = ParagraphStyle(
        'CustomTitle', parent=styles['Title'],
        fontSize=28, textColor=colors.HexColor('#1a1a2e'),
        spaceAfter=6 * mm,
    )
    style_subtitle = ParagraphStyle(
        'CustomSubtitle', parent=styles['Normal'],
        fontSize=14, textColor=colors.HexColor('#4a4a6a'),
        spaceAfter=4 * mm, alignment=TA_CENTER,
    )
    style_h1 = ParagraphStyle(
        'H1', parent=styles['Heading1'],
        fontSize=18, textColor=colors.HexColor('#1a1a2e'),
        spaceBefore=8 * mm, spaceAfter=4 * mm,
    )
    style_h2 = ParagraphStyle(
        'H2', parent=styles['Heading2'],
        fontSize=14, textColor=colors.HexColor('#2d2d5e'),
        spaceBefore=6 * mm, spaceAfter=3 * mm,
    )
    style_body = ParagraphStyle(
        'CustomBody', parent=styles['Normal'],
        fontSize=10, leading=14, alignment=TA_JUSTIFY,
    )
    style_small = ParagraphStyle(
        'Small', parent=styles['Normal'],
        fontSize=8, textColor=colors.HexColor('#666666'),
    )

    # Brand colours
    BRAND_DARK = colors.HexColor('#1a1a2e')
    BRAND_GREEN = colors.HexColor('#27ae60')
    BRAND_YELLOW = colors.HexColor('#f39c12')
    BRAND_RED = colors.HexColor('#e74c3c')
    BRAND_GREY = colors.HexColor('#95a5a6')

    elements = []

    # ── Cover Page ──
    elements.append(Spacer(1, 6 * cm))
    elements.append(Paragraph('EnterpriseIQ', style_title))
    elements.append(Paragraph(
        'RBI FREE AI Framework<br/>Compliance Mapping Report',
        ParagraphStyle('CoverSub', parent=style_subtitle, fontSize=18, alignment=TA_CENTER),
    ))
    elements.append(Spacer(1, 2 * cm))
    elements.append(Paragraph(f'Prepared for: {customer_name}', style_subtitle))
    elements.append(Paragraph(f'Date: {report["generated_date"]}', style_subtitle))
    elements.append(Paragraph(f'Platform: {report["platform"]}', style_subtitle))
    elements.append(Spacer(1, 3 * cm))
    elements.append(HRFlowable(
        width='80%', thickness=1,
        color=BRAND_DARK, spaceAfter=4 * mm,
    ))
    elements.append(Paragraph(
        'CONFIDENTIAL — For internal compliance use only.',
        ParagraphStyle('Conf', parent=style_small, alignment=TA_CENTER),
    ))
    elements.append(PageBreak())

    # ── Executive Summary ──
    elements.append(Paragraph('Executive Summary', style_h1))
    score = report['overall_score']
    verdict = report['summary']['verdict']
    score_color = (
        '#27ae60' if score >= 90 else
        '#f39c12' if score >= 75 else
        '#e74c3c'
    )
    elements.append(Paragraph(
        f'Overall Compliance Score: '
        f'<font color="{score_color}" size="16"><b>{score}%</b></font>',
        style_body,
    ))
    elements.append(Paragraph(f'<b>Verdict:</b> {verdict}', style_body))
    elements.append(Spacer(1, 4 * mm))

    # Summary table
    summary = report['summary']
    summary_data = [
        ['Metric', 'Count'],
        ['Total Requirements', str(summary['total_requirements'])],
        ['Fully Met', str(summary['met'])],
        ['Partially Met', str(summary['partial'])],
        ['Not Met', str(summary['not_met'])],
        ['Not Applicable', str(summary['not_applicable'])],
        ['Gaps Identified', str(summary['total_gaps'])],
    ]
    summary_table = Table(summary_data, colWidths=[8 * cm, 4 * cm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BRAND_DARK),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 6 * mm))

    # Sutra score overview table
    elements.append(Paragraph('Score by Sutra', style_h2))
    sutra_data = [['#', 'Sutra', 'Score', 'Met', 'Partial', 'Gaps']]
    for sid, s in report['sutras'].items():
        sutra_data.append([
            str(s['sutra_number']),
            s['name'],
            f'{s["score"]}%',
            str(s['met']),
            str(s['partial']),
            str(s['not_met']),
        ])
    sutra_table = Table(sutra_data, colWidths=[1 * cm, 5 * cm, 2 * cm, 1.5 * cm, 2 * cm, 1.5 * cm])
    sutra_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BRAND_DARK),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
    ]))
    elements.append(sutra_table)
    elements.append(PageBreak())

    # ── Per-Sutra Detail Pages ──
    for sid, s in report['sutras'].items():
        elements.append(Paragraph(
            f'Sutra {s["sutra_number"]}: {s["name"]} — {s["score"]}%',
            style_h1,
        ))
        elements.append(Paragraph(s['description'], style_body))
        elements.append(Paragraph(
            f'<i>Reference: {s["rbi_reference"]}</i>', style_small,
        ))
        elements.append(Spacer(1, 4 * mm))

        for req in s['requirements']:
            status_map = {
                'met': ('✓ MET', BRAND_GREEN),
                'partial': ('◐ PARTIAL', BRAND_YELLOW),
                'not_met': ('✗ NOT MET', BRAND_RED),
                'not_applicable': ('— N/A', BRAND_GREY),
            }
            status_label, status_color = status_map.get(
                req['status'], ('?', BRAND_GREY)
            )

            elements.append(Paragraph(
                f'<b>[{req["id"]}]</b> {req["requirement"]} — '
                f'<font color="{status_color.hexval()}">{status_label}</font>',
                style_h2,
            ))
            elements.append(Paragraph(
                f'<b>EnterpriseIQ Feature:</b> {req["enterpriseiq_feature"]}',
                style_body,
            ))

            if req.get('evidence'):
                evidence_text = '<br/>'.join(
                    f'• {e}' for e in req['evidence']
                )
                elements.append(Paragraph(
                    f'<b>Evidence:</b><br/>{evidence_text}', style_small,
                ))

            if req.get('gap'):
                elements.append(Paragraph(
                    f'<font color="{BRAND_RED.hexval()}"><b>Gap:</b></font> {req["gap"]}',
                    style_body,
                ))

            if req.get('remediation'):
                elements.append(Paragraph(
                    f'<font color="{BRAND_GREEN.hexval()}"><b>Remediation:</b></font> '
                    f'{req["remediation"]}',
                    style_body,
                ))

            if req.get('notes'):
                elements.append(Paragraph(
                    f'<i>Note: {req["notes"]}</i>', style_small,
                ))

            elements.append(Spacer(1, 3 * mm))

        elements.append(PageBreak())

    # ── Gap Analysis ──
    if report['gaps']:
        elements.append(Paragraph('Gap Analysis', style_h1))
        gap_data = [['ID', 'Sutra', 'Requirement', 'Severity', 'Gap Description']]
        for gap in report['gaps']:
            gap_data.append([
                gap['requirement_id'],
                gap['sutra'],
                Paragraph(gap['requirement'], style_small),
                gap['severity'].upper(),
                Paragraph(gap['gap'], style_small),
            ])
        gap_table = Table(gap_data, colWidths=[1.5 * cm, 3 * cm, 4 * cm, 2 * cm, 5.5 * cm])
        gap_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), BRAND_DARK),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fff3f3')]),
        ]))
        elements.append(gap_table)
        elements.append(PageBreak())

    # ── Remediation Roadmap ──
    if report['remediations']:
        elements.append(Paragraph('Remediation Roadmap', style_h1))
        rem_data = [['Priority', 'ID', 'Sutra', 'Remediation', 'Effort']]
        # Sort by priority
        sorted_rem = sorted(
            report['remediations'],
            key=lambda r: {'high': 0, 'medium': 1, 'low': 2}.get(r['priority'], 3),
        )
        for rem in sorted_rem:
            rem_data.append([
                rem['priority'].upper(),
                rem['requirement_id'],
                rem['sutra'],
                Paragraph(rem['remediation'], style_small),
                rem['effort'],
            ])
        rem_table = Table(rem_data, colWidths=[2 * cm, 1.5 * cm, 3 * cm, 7 * cm, 2.5 * cm])
        rem_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), BRAND_DARK),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0fff0')]),
        ]))
        elements.append(rem_table)

    # ── Footer ──
    elements.append(Spacer(1, 2 * cm))
    elements.append(HRFlowable(width='100%', thickness=0.5, color=colors.grey))
    elements.append(Paragraph(
        f'Generated by EnterpriseIQ on {report["generated_date"]}. '
        'This report is auto-generated and should be reviewed by the compliance team.',
        style_small,
    ))

    # Build PDF
    doc.build(elements)
    return buffer.getvalue()
