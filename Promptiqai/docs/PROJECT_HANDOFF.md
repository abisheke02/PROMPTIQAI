# EnterpriseIQ — Project Handoff

**This is a living document.** Update it at the end of each working session instead of starting a new one. A polished, shareable version of the competitive/strategy sections lives at the artifact linked below — keep both in sync when either changes materially.

Shareable dossier: https://claude.ai/code/artifact/f8401418-9309-484e-990d-24f2c7bbe38a

Last updated: September 2026

---

## 1. What EnterpriseIQ is

A fully on-premise, air-gapped RAG platform for regulated industries (banking, healthcare, pharma, defence). Llama3 + embeddings run locally via Ollama, vector search runs on a local Elasticsearch index, every query is logged to a local Postgres audit trail. No external API calls anywhere in the query path.

## 2. Competitive landscape (summary)

| Platform | Deployment | Core drawback |
|---|---|---|
| Glean | Cloud SaaS only, $50+/user/mo | No self-hosting; fails data-residency requirements outright |
| Microsoft Copilot / Azure OpenAI "on your data" | M365 tenant, cloud inference | Not actually air-gapped; inference leaves the building to Azure |
| IBM watsonx Assistant | On-prem possible, $100K+/yr | Opaque pricing; NLU behind newer open-weight models |
| Zylon | On-prem/air-gapped, commercial | Closed single-vendor stack; no compliance content out of the box |
| Onyx | Self-hosted, MIT, $20/user/mo or free | Strong generalist retrieval, but zero domain/compliance logic |
| Rasa | On-prem/air-gapped framework | Dialogue framework, not a document-grounded RAG platform |
| **EnterpriseIQ** | **On-prem, fully air-gapped** | Not yet proven at scale — no reference customer, single-node search |

**The gap none of them close:** cloud-native tools can't clear data-residency requirements; the genuinely on-prem ones ship zero regulatory-compliance content. EnterpriseIQ is the only one with both air-gapped deployment *and* working compliance/fraud-detection features today.

## 3. Feature scope (grounded in actual code, not the pitch)

**Core retrieval & chat** — Shipped: RAG chat with citations, Databricks sync, PDF upload, Jira/HRMS connectors. Planned: S3 connector, generic internal DB connector.

**Automation** — Shipped: preset & custom agents, scheduled workflows, tool integrations (Slack, email, Jenkins, Ansible, REST API).

**Compliance & verticals** — Shipped: banking module (RBI/SEBI/PMLA/PCI-DSS) with fraud detection engine, healthcare module (HIPAA/HL7/PHI redaction), pharma module (FDA 21 CFR Part 11/CDSCO), defence module (ITAR/classification redaction). Planned: explicit RBI FREE AI Framework mapping.

**Platform & admin** — Shipped: RBAC (analyst/manager/admin), audit log with CSV export, multi-tenant workspaces + per-tenant SSO, identity management (bulk import, groups), operations monitoring (health/metrics/alerts). **Gaps**: secrets stored in plaintext, hardcoded dev JWT secret, zero automated tests, single-node Elasticsearch.

## 4. Where to crack the market (priority order)

1. **Ride the 2026 Indian regulatory tailwind** — RBI's FREE AI Framework (7 Sutras), the July 2026 Cybersecurity Technology Risk Resilience Assurance Framework, and SEBI's August 2026 Cyber Suraksha Portal are brand new. First-mover on explicit framework mapping is a real timing window.
2. **Target the segment incumbents price out** — mid-size NBFCs/regional banks/insurers who can't justify IBM's or Copilot's pricing and need real data residency.
3. **Sell compliance as a feature, not a slide** — fraud detection and the 4 industry checklists are working code today; competitors would need months to reach parity.
4. **Undercut total cost of ownership** — CPU-only inference, open-weight models, no per-seat tax.
5. **Sell the platform, not one deployment** — multi-tenant + per-tenant SSO lets one install serve multiple regulated clients.

## 5. Roadmap

**Shipped (Phases 1–5):** core RAG/chat/RBAC/audit (1–2) → agents/workflows/tools (3) → industry modules/fraud detection (4) → multi-tenant/SSO/identity/operations (5). This session: rebrand to EnterpriseIQ, native (non-Docker) deployment, sidebar nav redesign, ~15 backend bugs fixed in the Phase 5 modules.

**Immediate (0–2 weeks):**
- [ ] Encrypt Databricks/SSO secrets at rest; replace hardcoded dev JWT secret
- [ ] Automated tests for Agents, Workflows, Tenants, Identity, Operations (currently zero)
- [ ] S3 connector + generic internal DB connector
- [ ] Refresh remaining docs still describing the old Docker-only setup

**Near-term (1–2 months):**
- [ ] Production-harden Elasticsearch (currently single-node, yellow status)
- [ ] Connector parity push toward Onyx's 40+ (Slack, Confluence, SharePoint, Drive)
- [ ] Formalize pricing/packaging model

**Mid-term (3–6 months):**
- [ ] RBI FREE AI Framework compliance-mapping report generator
- [ ] Land one reference pilot (mid-size NBFC or regional insurer)
- [ ] SOC2 Type 1 readiness

## 6. Session handoff — technical state

| Service | Address |
|---|---|
| Frontend | `localhost:3003` |
| Backend API | `localhost:8010` |
| Postgres | `localhost:5434` |
| Elasticsearch | `localhost:9200` |
| Ollama | `localhost:11434` |

**Start everything:** `powershell -ExecutionPolicy Bypass -File start-native.ps1` (from `Promptiqai/`). Loads ports/secrets from `.env`. Ollama is a standalone Windows service and isn't managed by this script.

**Recurring friction:** environment/session restarts kill Elasticsearch, backend, and frontend (Postgres survives as a detached OS process). Always run `start-native.ps1` first before assuming something crashed.

**Bugs fixed this session** (all in the concurrently-added Phase 5 modules — agents, workflows, industries, tenants, auth, identity, operations):
- Circular-import auth bug: `Depends(get_current_user())` was calling the function immediately instead of passing it by reference — fixed across `tenants/router.py`, `auth/router.py`, `identity/router.py`, `operations/router.py` by giving each a self-contained `get_current_user`, matching the working pattern already in `agents/router.py`.
- Corrupted default DB connection strings (a `[REDACTED_CONN_STRING]` artifact, likely from an automated secret-redaction pass) restored in `auth/models.py`, `operations/collector.py`, `operations/models.py`, `operations/router.py`.
- `:param::jsonb` bind syntax silently fails in SQLAlchemy's `text()` — this is why preset agents never seeded. Fixed with `CAST(:param AS jsonb)` in `agents/models.py`, `agents/presets.py`, `workflows/models.py`.
- `db/migrations/add_phase5_tables.sql` and `add_phase5a_tables.sql` were never applied to the database — `/tenants`, `/identity/users`, `/operations/*` all 500'd until run. Also fixed a migration bug referencing a non-existent `audit_queries` table (actual: `audit_log`) with the wrong `tenant_id` column type (`INTEGER` vs. the actual `TEXT`/UUID `tenants.id`).

**Pick up here next:** the Immediate roadmap row above — security hardening and test coverage are the two items most likely to block a real customer pilot.
