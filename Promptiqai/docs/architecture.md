# EnterpriseIQ — Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Private VPC / Laptop                     │
│                                                              │
│  ┌──────────┐    ┌──────────────┐    ┌───────────────────┐  │
│  │  React   │───▶│   FastAPI    │───▶│  Elasticsearch    │  │
│  │ Frontend │◀───│   Backend    │◀───│  (vector store)   │  │
│  │  :3000   │    │   :8000      │    │     :9200         │  │
│  └──────────┘    └──────┬───────┘    └───────────────────┘  │
│                         │                                    │
│                    ┌────▼─────┐    ┌───────────────────┐    │
│                    │  Ollama  │    │    PostgreSQL      │    │
│                    │  Llama3  │    │  (audit + users)  │    │
│                    │  :11434  │    │     :5432         │    │
│                    └──────────┘    └───────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Databricks (data source)               │    │
│  │         Delta tables → pipeline/ingest.py           │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                         ▲
                    Zero internet
                  at query time
```

## RAG Query Flow

```
User question
     │
     ▼
1. Embed query        (BAAI/bge-small-en-v1.5, runs locally)
     │
     ▼
2. Vector search      (Elasticsearch KNN, top-5 chunks)
     │
     ▼
3. Build prompt       (context chunks + question + grounding instruction)
     │
     ▼
4. LLM generation     (Llama3 via Ollama, streamed token by token)
     │
     ▼
5. Stream to UI       (FastAPI StreamingResponse → React reader)
     │
     ▼
6. Log to audit       (Postgres: user_id, query, doc_ids, timestamp)
```

## Data Ingestion Flow

```
Databricks Delta table
     │
     ▼
pipeline/ingest.py
     │
     ├── Read documents (databricks-sdk or local demo JSON)
     ├── Chunk (400 words / 50 overlap via LangChain splitter)
     ├── Embed (BAAI/bge-small-en-v1.5 → 384-dim vectors)
     └── Index into Elasticsearch (content + vector + metadata)
```

## Technology Stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | React + Vite + Tailwind | Fast build, professional UI |
| Backend | FastAPI + Python | Async streaming, auto-docs |
| LLM | Llama3 via Ollama | 100% local, GPU accelerated |
| Embeddings | BAAI/bge-small-en-v1.5 | 130MB, local, fast |
| Vector store | Elasticsearch 8.11 | KNN + keyword hybrid search |
| Relational DB | PostgreSQL 15 | Audit log, users |
| Data source | Databricks + Delta | Enterprise data lake |
| Container | Docker Compose | One command start |

## Security Boundaries (Phase 1)

- All services run inside Docker network — no external exposure
- JWT tokens for API auth (8-hour expiry)
- Audit log for every query
- No data sent to external AI services

## Security Gaps (Phase 2 — required before production)

- [ ] Document-level ACL on Elasticsearch
- [ ] AWS KMS encryption at rest
- [ ] Secrets in AWS Secrets Manager (not .env files)
- [ ] Replace Ollama with vLLM for multi-user throughput
- [ ] Observability: Prometheus + Grafana + OpenTelemetry
- [ ] Disaster recovery: Postgres + Elasticsearch backup strategy
