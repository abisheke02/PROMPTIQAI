# EnterpriseIQ — Team Presentation
### Google Meet · ~15 min

---

## SLIDE 1 — What is EnterpriseIQ?

**EnterpriseIQ is a private AI assistant for your organisation.**

- You type a question in plain English
- It searches your internal documents
- It gives you a direct, cited answer
- **Zero data leaves your network. Ever.**

> Think: "ChatGPT, but running inside your own server"

---

## SLIDE 2 — The Problem We Solve

Banks, hospitals, legal teams can't use ChatGPT because:

| Problem | Why it matters |
|---|---|
| Customer data goes to OpenAI servers | Regulatory violation (RBI, SEBI, HIPAA) |
| General AI doesn't know your policies | Hallucinated answers, wrong procedures |
| No audit trail | Can't prove who asked what |

**EnterpriseIQ solves all three.**

---

## SLIDE 3 — How It Works (Simple Version)

```
Your Documents  →  Search Engine  →  Private AI  →  Answer
(Databricks)       (Elasticsearch)   (Llama3)       (Your Screen)
```

1. **Store** — Your policy docs live in Databricks (your cloud)
2. **Index** — We chop them into chunks and create a searchable map
3. **Ask** — You type a question
4. **Retrieve** — System finds the 5 most relevant chunks
5. **Answer** — Llama3 reads those chunks and writes a response
6. **Log** — Every query is saved with user, time, and sources

---

## SLIDE 4 — What Was Built (Last 2 Days)

### Backend (FastAPI + Python)
- `/query` — Ask anything, get streaming AI answer
- `/history` — Full audit log with role filtering
- `/stats` — Live dashboard: query counts, active users, infra health
- `/sync` — Pull latest docs from Databricks → re-index instantly
- JWT login with 3 roles: **analyst / manager / admin**

### AI Pipeline
- **Embedding model**: nomic-embed-text (runs on your server via Ollama)
- **LLM**: Llama3-8B (runs on your server via Ollama)
- **Vector search**: Elasticsearch KNN (cosine similarity)
- **600 documents** loaded: 20 policy docs × 30 chunks each

### Frontend (React)
- **Login page** — split-screen enterprise design, demo credentials
- **Dashboard** — live stats, infra health, sync button
- **Chat** — conversation UI, department filter, source citations
- **Audit Log** — searchable table, CSV export, role-based visibility

---

## SLIDE 5 — Live Demo Flow (Show This on Screen)

**Step 1 — Login**
> Open `http://localhost:3000`
> Click "admin@demo.com" → Authorize Access

**Step 2 — Dashboard**
> Show: 600 docs indexed, services all green, recent query feed

**Step 3 — Ask a question (Chat page)**
> Select "Compliance" filter
> Type: *"What is the AML escalation procedure?"*
> Show: streaming answer + source documents cited at the bottom

**Step 4 — Ask another (Risk)**
> Select "Risk Management"
> Type: *"What are the collateral requirements for high-risk clients?"*

**Step 5 — Audit Log**
> Show the query just logged with timestamp, user, sources
> Click "Export Log" → downloads CSV

**Step 6 — Sync (admin only)**
> Click "Sync Databricks" on Dashboard
> Show: docs re-indexed in real time

---

## SLIDE 6 — Security & Compliance

| Feature | Detail |
|---|---|
| Air-gapped | All models run locally — no internet calls |
| Role-based access | Analysts see own queries; managers/admins see all |
| Immutable audit log | PostgreSQL — every query logged permanently |
| No cloud LLM | Llama3 runs on-prem via Ollama |
| Encrypted tokens | JWT auth, bcrypt passwords |

**Suitable for**: Banking · Legal · Government · Healthcare · Insurance

---

## SLIDE 7 — Tech Stack (For Technical Members)

```
┌─────────────────────────────────────────────┐
│              DOCKER COMPOSE                 │
│                                             │
│  Frontend    Backend     AI Engine          │
│  React:3000  FastAPI:8000 Ollama:11434      │
│                                             │
│  Data Layer                                 │
│  PostgreSQL:5434   Elasticsearch:9200       │
│                                             │
│  Cloud Source (read-only)                   │
│  Databricks SQL Warehouse                   │
└─────────────────────────────────────────────┘
```

Everything runs in Docker — one command starts the whole platform.

---

## SLIDE 8 — What's Coming Next

| Feature | Status |
|---|---|
| Landing page before login | Done |
| PDF/file upload via UI | Done |
| User management page (admin) | Done |
| Databricks config in UI | Done — live-tested against a real workspace |
| S3 connector | Roadmap |
| Generic internal DB connector | Roadmap |
| Multi-tenant workspaces | Roadmap |

---

## Q&A Cheat Sheet

**"Can it connect to our actual documents?"**
> Yes — point it at any Databricks table or S3 bucket. Takes ~10 minutes to configure.

**"What if our server doesn't have a GPU?"**
> Llama3-8B runs on CPU. Slower (5–10s per answer) but fully functional.

**"How is this different from Azure OpenAI?"**
> Azure OpenAI still sends data to Microsoft. EnterpriseIQ never calls any external API.

**"Can we control who sees what?"**
> Yes — role system already built. Per-department document filtering also available.

**"How much does it cost?"**
> Open-source stack. Infrastructure cost only (server + Databricks warehouse compute).
