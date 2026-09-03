# EnterpriseIQ — Project Handoff

**This is a living document.** Update it at the end of each working session instead of starting a new one. A polished, shareable version of the competitive/strategy sections lives at the artifact linked below — keep both in sync when either changes materially.

Shareable dossier: https://claude.ai/code/artifact/f8401418-9309-484e-990d-24f2c7bbe38a

Last updated: September 2026 (competitor section deepened with cited pain points)

---

## 1. What EnterpriseIQ is

A fully on-premise, air-gapped RAG platform for regulated industries (banking, healthcare, pharma, defence). Llama3 + embeddings run locally via Ollama, vector search runs on a local Elasticsearch index, every query is logged to a local Postgres audit trail. No external API calls anywhere in the query path.

## 2. Competitive landscape

Full per-competitor breakdown (best-at / pain points / structural gap / counter-move) lives in the dossier artifact — this is the condensed version.

| Platform | Best at | Real pain points | Structural gap | Our counter-move |
|---|---|---|---|---|
| **Glean** | Permission-aware search, 100+ connectors | Slow/inconsistent/hallucinated answers; false "access denied" errors; opaque $50+/user/mo pricing | Multi-tenant cloud SaaS only — disqualified for RBI/SEBI/HIPAA data before the demo starts; stops at find-and-summarize, no real automation | Air-gapped by construction + agents/workflows that actually act |
| **Microsoft Copilot / Azure "on your data"** | Zero-friction M365 distribution | Microsoft's own docs warn against regulatory/legal use; accuracy NPS fell to -24.1 (Sep 2025); only 5% of pilots reach scale (Gartner); amplifies over-permissioned file access | "Your tenant" is a storage claim, not an inference claim — calls still leave to Azure OpenAI; generic assistant, no compliance/fraud logic | Quote Microsoft's own compliance disclaimer back at prospects; pair real air-gapping with purpose-built compliance modules |
| **IBM watsonx Assistant** | Strong NLP/intent handling, SOC2/HIPAA/FedRAMP certs | Steep setup curve; enterprise scalability/telemetry gaps; "enterprise software" UI; needs "enterprise patience" | $100K+/yr + consumption fees prices out mid-size NBFCs/regional banks entirely; NLU behind newer open-weight models | Undercut TCO by an order of magnitude (CPU-only, open-weight); build toward same certifications over time |
| **Onyx** (ex-Danswer) | Genuinely open (MIT), true air-gapped option, 40+ connectors | Self-hosting needs real Docker/K8s skill; unpolished UI; limited formal SLAs | Pure retrieval infrastructure — zero compliance/fraud/taxonomy content | "Everything Onyx gives you, plus the compliance layer you'd spend 6 months building yourself" |
| **Zylon** | Turnkey on-prem install, fixed-cost licensing | Customer review claims (5/5, 292 reviews) absent from any independent platform — unverifiable; patch/backup/DR still on customer's IT | Requires dedicated GPU hardware/servers (real capex); closed single-vendor stack; no compliance content | We run CPU-only — no GPU capex — and ship the compliance layer Zylon doesn't |
| **EnterpriseIQ** | Air-gapped + compliance content + fraud detection, together | Not yet proven at scale | No reference customer, single-node search, zero test coverage | — |

*(Rasa also competes at the infrastructure layer but is a dialogue-management framework, not a document-grounded RAG platform — lower priority to track closely.)*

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
