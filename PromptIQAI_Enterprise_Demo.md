# 🚀 EnterpriseIQ — Enterprise Demo Reference
> **Complete walkthrough of every major feature built in this tool — ready for enterprise presentation.**

---

## 📌 What Is EnterpriseIQ?

**EnterpriseIQ** is a **fully on-premise, enterprise-grade Retrieval-Augmented Generation (RAG) platform** built for organizations — specifically banking/financial sector — that need to query their internal documents using AI, **without sending any data to OpenAI or any external cloud LLM**.

> **Key selling point:** 100% private. Your documents never leave your servers. The AI runs locally.

---

## 🏗️ Full System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                         USER BROWSER                             │
│              React Frontend (Vite + React Router)               │
│         ┌──────────────────────────────────────────┐            │
│         │  Login → Dashboard → Chat → Upload →     │            │
│         │  History → Users → Settings              │            │
│         └──────────────────────────────────────────┘            │
└───────────────────────────┬──────────────────────────────────────┘
                            │  JWT-authenticated REST API
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                    FastAPI Backend (:8000)                       │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────────────────┐ │
│  │  Auth/JWT   │  │  RAG Engine │  │  Admin APIs              │ │
│  │  /auth/login│  │  /query     │  │  /users /upload /settings│ │
│  └─────────────┘  └──────┬──────┘  └──────────────────────────┘ │
└──────────────────────────┼───────────────────────────────────────┘
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
┌──────────────┐  ┌────────────────┐  ┌──────────────────────┐
│  PostgreSQL  │  │ Elasticsearch  │  │  Ollama (Local LLM)  │
│  (:5434)     │  │  (:9200)       │  │  (:11434)            │
│  Users       │  │  Vector Index  │  │  llama3 (generate)   │
│  Audit Log   │  │  promptiq_docs │  │  nomic-embed-text    │
│  Settings    │  │  768-dim       │  │  (embed, 768 dims)   │
└──────────────┘  └────────────────┘  └──────────────────────┘
                                              ▲
                                    ┌─────────┴──────────┐
                                    │  Databricks        │
                                    │  Delta Lake        │
                                    │  promptiq.documents│
                                    └────────────────────┘
```

---

## 🖥️ Frontend — 7 Pages, What Each Does

| Page | Route | Who Can Access | What it Does |
|------|--------|---------------|--------------|
| **Login** | `/` | All | JWT login form, dark mode, animated gradient |
| **Dashboard** | `/dashboard` | All | Live stats: total queries, docs indexed, active users, service health tiles |
| **Chat** | `/chat` | All | Ask questions, get streamed AI answers, see source documents cited |
| **Upload** | `/upload` | Admin, Manager | Upload PDF/TXT docs, pick department + doc type, triggers chunking + embedding |
| **History** | `/history` | All (scoped) | Analysts see own queries; Managers/Admins see ALL users' queries |
| **Users** | `/users` | Admin only | Create, delete, and change roles for users |
| **Settings** | `/settings` | Admin only | White-label the platform: company name, logo, colors, tagline |

---

## 🔑 Authentication & Role-Based Access Control (RBAC)

### 3 User Roles Built-In

| Role | Permissions |
|------|-------------|
| `analyst` | Chat, view own history, dashboard |
| `manager` | Everything analyst can + upload documents + view ALL history |
| `admin` | Full access: user management, settings, sync with Databricks |

### How It Works
- Login issues a **JWT token** (HS256, 8-hour expiry)
- Every API request sends `Authorization: Bearer <token>`
- Backend decodes and validates the token on every call
- Role is embedded in the JWT payload — no extra DB lookup needed

### Demo Login Credentials (pre-seeded)
```
admin@demo.com    / demo123  → full admin access
manager@demo.com  / demo123  → upload + history
analyst@demo.com  / demo123  → chat + own history
```

> Passwords are stored using **bcrypt hashing** — NOT plain text.

---

## 🧠 RAG Pipeline — Step-by-Step (The Heart of the System)

This is what happens when an enterprise user asks a question:

### Step 1 — Embed the Query
```
User question: "What is the loan approval policy for retail?"
         ↓
Ollama (nomic-embed-text model) converts it to a 768-dimension vector
```

### Step 2 — Vector Search in Elasticsearch
```
768-dim query vector
         ↓
KNN (k-Nearest Neighbors) search in Elasticsearch index "promptiq_docs"
         ↓
Returns top 5 most semantically similar document chunks
(optional: filtered by department, e.g. "retail")
```

### Step 3 — Build the Context Prompt
```python
# Example prompt structure:
"""
You are EnterpriseIQ, a secure enterprise AI assistant for a bank.
Answer the question using ONLY the source documents provided below.
Always cite which Source number you used (e.g. "Source 1").
If the answer is not in the documents, say exactly:
"This information is not available in the current knowledge base."
Do NOT guess, speculate, or use general knowledge outside the documents.

--- SOURCE DOCUMENTS ---
[Source 1 | Doc: loan_policy_chunk3 | Dept: retail]
Retail loan approval requires a credit score above 700...

[Source 2 | Doc: loan_policy_chunk7 | Dept: retail]
...
--- END OF SOURCES ---

Question: What is the loan approval policy for retail?
Answer:
"""
```

### Step 4 — Llama3 Streams the Answer
```
Llama3 (running locally via Ollama)
         ↓
Streams tokens one by one → FastAPI SSE stream → Frontend renders in real-time
```

### Step 5 — Audit Logging
```
Every query is logged to PostgreSQL:
- user_id, question, retrieved_doc_ids, timestamp
```

---

## 📄 Document Upload Pipeline

When a manager uploads a file:

```
1. Upload PDF or TXT via UI
2. Backend extracts raw text
   - PDF: uses pypdf to extract text from all pages
   - TXT: direct decode
3. Text is split into 400-word chunks
4. Each chunk is embedded using nomic-embed-text (768 dims)
5. Each chunk is stored in Elasticsearch with:
   - content (text)
   - vector (768-dim float array)
   - doc_id (filename_based_chunkN)
   - department (e.g. "retail", "hr", "compliance")
   - doc_type (e.g. "policy", "report", "guideline")
   - chunk_index (position in the original document)
```

---

## 🗄️ PostgreSQL Database Schema

### Table 1: `users`
```sql
CREATE TABLE users (
    id           SERIAL PRIMARY KEY,
    email        TEXT UNIQUE NOT NULL,
    role         TEXT NOT NULL,         -- 'analyst', 'manager', 'admin'
    password_hash TEXT,                 -- bcrypt hash
    created_at   TIMESTAMP DEFAULT NOW()
);
```

### Table 2: `audit_log`
```sql
CREATE TABLE audit_log (
    id                SERIAL PRIMARY KEY,
    user_id           INTEGER,           -- FK to users.id
    query             TEXT NOT NULL,     -- The user's question
    retrieved_doc_ids TEXT[],            -- Array of doc_ids retrieved
    timestamp         TIMESTAMP DEFAULT NOW()
);
```

### Table 3: `settings`
```sql
CREATE TABLE settings (
    key   TEXT PRIMARY KEY,   -- e.g. 'company_name', 'logo_url', 'primary_color'
    value TEXT
);
```

---

## 📊 Elasticsearch Vector Index Schema

**Index name:** `promptiq_docs`

| Field | Type | Purpose |
|-------|------|---------|
| `content` | `text` | Actual text of the chunk (for display) |
| `vector` | `dense_vector` (768 dims, cosine) | Semantic search |
| `doc_id` | `keyword` | Identifier of the source document/chunk |
| `department` | `keyword` | Filter searches by department |
| `doc_type` | `keyword` | Filter by document type |
| `chunk_index` | `integer` | Position within the original document |

> Search type: **KNN with cosine similarity** — the industry standard for semantic document retrieval.

---

## 🔗 Databricks Integration

Two ways Databricks integrates with EnterpriseIQ:

### 1. Data Ingestion Pipeline (`pipeline/ingest.py`)
- Connects to Databricks SQL Warehouse via REST API (no SDK dependency)
- Runs: `SELECT id, content, department, doc_type FROM promptiq.documents`
- Pulls all enterprise documents → chunks → embeds → indexes into Elasticsearch
- Falls back to `demo_data.json` if no Databricks credentials present

### 2. Live Sync API (`POST /sync`)
- Admin can trigger a live sync from the running application
- Auto-discovers a running SQL Warehouse
- Deletes and rebuilds the Elasticsearch index from current Databricks data
- Returns: `{ docs_synced: N, chunks_indexed: M }`

### Databricks Delta Table Structure
```
Schema: promptiq
Table:  documents

Columns:
  id         → STRING  (document identifier)
  content    → STRING  (document text)
  department → STRING  ('retail', 'hr', 'compliance', 'it', etc.)
  doc_type   → STRING  ('policy', 'report', 'guideline', 'contract')
```

### File Storage Path in Databricks
```
dbfs:/user/hive/warehouse/promptiq.db/documents/
```

---

## 🌐 All REST API Endpoints

| Method | Endpoint | Auth | Role | Description |
|--------|----------|------|------|-------------|
| `GET` | `/health` | None | — | Service health check |
| `POST` | `/auth/login` | None | — | Login → returns JWT |
| `POST` | `/query` | JWT | Any | Ask a question → SSE stream |
| `GET` | `/history` | JWT | Any | Query history (scoped by role) |
| `GET` | `/stats` | JWT | Any | Dashboard statistics |
| `POST` | `/upload` | JWT | Admin/Manager | Upload document → embed → index |
| `GET` | `/users` | JWT | Admin | List all users |
| `POST` | `/users` | JWT | Admin | Create user |
| `DELETE` | `/users/{id}` | JWT | Admin | Delete user |
| `PATCH` | `/users/{id}` | JWT | Admin | Change user role |
| `GET` | `/settings` | JWT | Admin | Read platform settings |
| `POST` | `/settings` | JWT | Admin | Save platform settings |
| `GET` | `/branding` | None | — | Public branding (company name, logo, color) |
| `POST` | `/sync` | JWT | Admin/Manager | Sync docs from Databricks → Elasticsearch |

---

## 🐳 Infrastructure — Docker Compose Services

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| `postgres` | `postgres:15-alpine` | 5434 | Users, audit, settings storage |
| `elasticsearch` | `elasticsearch:8.11.0` | 9200 | Vector search index |
| `ollama` | `ollama/ollama` | 11434 | Local LLM (Llama3 + nomic-embed) |
| `backend` | Custom (FastAPI) | 8000 | REST API + RAG engine |
| `frontend` | Custom (React + Nginx) | 3000 | React SPA |

> All services are **health-checked**. Backend waits for Postgres and Elasticsearch to be healthy before starting.

---

## 🔒 Security Features

| Feature | Implementation |
|---------|---------------|
| Password storage | **bcrypt** — industry standard, salted hashing |
| Session management | **JWT** (HS256), 8-hour expiry |
| API protection | Every endpoint except `/health`, `/auth/login`, `/branding` requires JWT |
| Admin isolation | Role check on every sensitive endpoint |
| Self-delete protection | Admin cannot delete their own account |
| Data privacy | LLM runs **100% locally** via Ollama — no data ever sent externally |

---

## 📡 Live Demo Flow (Suggested Order)

1. **Open** `http://localhost:3000` → Show the branded login screen
2. **Login as admin** (`admin@demo.com / demo123`)
3. **Dashboard** → Show service health tiles (ES, Ollama, Postgres, Databricks status)
4. **Upload** → Upload a PDF (e.g., `demo_document.txt`) → Watch it chunk + embed
5. **Chat** → Ask: *"What are the key points in this document?"* → Watch real-time token streaming
6. **History** → Show the logged query with retrieved doc IDs
7. **Users** → Create a new analyst account live
8. **Settings** → Change company name to the client's name live
9. **Logout** → Login as `analyst@demo.com` → Show restricted access (no users/settings tab)
10. **Tech slide** → Show architecture diagram + Databricks Delta table path

---

## ⚡ Key Differentiators vs. Generic Chatbots

| Factor | EnterpriseIQ | Generic ChatGPT/Copilot |
|--------|------------|------------------------|
| Data stays on-premise | ✅ Yes | ❌ No |
| Answers from YOUR docs only | ✅ Yes | ❌ General knowledge |
| Cites exact source documents | ✅ Yes | ❌ No |
| Role-based access control | ✅ Yes | ❌ No |
| Full query audit trail | ✅ Yes | ❌ No |
| Databricks Delta Lake integration | ✅ Yes | ❌ No |
| White-label branding | ✅ Yes | ❌ No |
| Deployable in 1 command (`docker-compose up`) | ✅ Yes | ❌ No |

---

## 🗺️ Tech Stack Summary

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, React Router |
| Backend | FastAPI (Python), SQLAlchemy |
| Auth | JWT (python-jose), bcrypt |
| Vector DB | Elasticsearch 8.11 (KNN dense_vector) |
| Embeddings | Ollama + `nomic-embed-text` (768 dims) |
| LLM | Ollama + `llama3` (fully local) |
| Relational DB | PostgreSQL 15 |
| Data Warehouse | Databricks Delta Lake |
| Containerization | Docker + Docker Compose |
| Streaming | FastAPI `StreamingResponse` + SSE |
