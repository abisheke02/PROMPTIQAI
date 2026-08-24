# EnterpriseIQ

**Enterprise AI that queries private data — without sending anything to the internet.**

Built for BFSI, Legal, and Government — sectors where data cannot leave the organisation.

---

## What it is

EnterpriseIQ is a private AI platform that lets enterprise teams ask questions about their own data using natural language. The AI runs entirely inside their infrastructure — no OpenAI, no data leaving the boundary, full compliance readiness out of the box.

## How it works

```
1. Ingest   — Databricks Delta tables are chunked, embedded, and indexed in Elasticsearch
2. Query    — User asks a question via the React UI
3. Retrieve — RAG pipeline finds the most relevant document chunks (vector search)
4. Generate — Llama3 (running locally via Ollama) generates a grounded answer with citations
5. Log      — Every query is written to the Postgres audit table
```

## What makes it different

- **Zero internet dependency** at query time — Llama3 runs on your own GPU
- **Every answer cites the source** Databricks document
- **Full audit trail** — who asked, when, what documents were retrieved
- **Deployable inside any AWS VPC** — one command starts everything

---

## Quick Start

### Prerequisites

- Docker Desktop with GPU support enabled
- NVIDIA GPU + Container Toolkit (for Llama3 inference speed)

### 1. Clone and configure

```bash
git clone https://github.com/yourusername/promptiq.git
cd promptiq
cp .env.example .env
# Edit .env — add your DATABRICKS_HOST and DATABRICKS_TOKEN
```

### 2. Start all services

```bash
docker-compose up -d
# Wait ~60 seconds for services to become healthy
docker-compose ps  # all should show "healthy"
```

### 3. Pull Llama3 (one time, ~4.7 GB)

```bash
docker exec -it promptiqai-ollama-1 ollama pull llama3
```

### 4. Generate and ingest demo data

```bash
# Generate 600 realistic banking documents
python pipeline/generate_demo_data.py

# Ingest into Elasticsearch (uses local demo data)
python pipeline/ingest.py --demo

# OR if Databricks credentials are configured in .env:
python pipeline/ingest.py
```

### 5. Open the demo

```
http://localhost:3000
Login: analyst@demo.com / demo123
```

---

## Project Structure

```
promptiq/
├── backend/
│   ├── main.py           # FastAPI app — auth, query, history routes
│   ├── rag/
│   │   ├── retriever.py  # Vector search in Elasticsearch
│   │   ├── prompt.py     # RAG prompt assembler
│   │   ├── generator.py  # Ollama streaming interface
│   │   └── pipeline.py   # Full RAG chain
│   ├── db/
│   │   ├── audit.py      # Postgres audit log
│   │   └── init.sql      # Schema
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/pages/
│   │   ├── Login.jsx     # Role-based login
│   │   ├── Chat.jsx      # Streaming chat + source citations
│   │   └── History.jsx   # Audit log viewer
│   └── Dockerfile
├── pipeline/
│   ├── ingest.py              # Databricks → Elasticsearch pipeline
│   └── generate_demo_data.py  # Banking demo data generator
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Demo Credentials

| Email | Password | Role |
|---|---|---|
| analyst@demo.com | demo123 | analyst |
| manager@demo.com | demo123 | manager |
| admin@demo.com | demo123 | admin |

---

## API Reference

Auto-generated docs: `http://localhost:8000/docs`

| Route | Method | Description |
|---|---|---|
| `/health` | GET | Service health check |
| `/auth/login` | POST | Returns JWT token |
| `/query` | POST | Streaming RAG query |
| `/history` | GET | User's audit log |

---

## Troubleshooting

**Ollama is slow (CPU mode)**
```bash
docker exec promptiqai-ollama-1 nvidia-smi
# If GPU not detected, reinstall NVIDIA Container Toolkit
docker-compose down && docker-compose up -d --force-recreate ollama
```

**Elasticsearch fails to start**
```bash
# Increase virtual memory (required on Linux/WSL)
sudo sysctl -w vm.max_map_count=262144
```

**Backend can't connect to Elasticsearch**
```bash
curl http://localhost:9200/_cluster/health
docker-compose logs elasticsearch
```

---

## Phase Roadmap

| Phase | Status | Scope |
|---|---|---|
| Phase 1 | Done | Demo — Databricks RAG, private LLM, audit log, Docker |
| Phase 2 | Planned | Document-level ACL, vLLM inference, KMS encryption, observability |
| Phase 3 | Roadmap | AWS Marketplace, multi-tenant, enterprise support |
