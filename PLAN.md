# LexLedgerAI - PLAN

## Objective

Build LexLedgerAI as a self-hosted, fintech/regtech-flavored agentic RAG workspace for legal, regulatory, and ledger-adjacent document intelligence.

The project should also truthfully support a narrow Capgemini-ready cloud story:

Built LexLedgerAI, a Cloud Run-deployable legal/regulatory RAG workspace with FastAPI, React, LangGraph-style agent orchestration, SQLite FTS/BM25 retrieval with optional Qdrant vector hybrid retrieval using Ollama semantic embeddings or local hashing fallback vectors, Gemini/OpenRouter/Ollama provider abstraction, structured query logging, and citation-backed verifier workflows.

## Scope

### In Scope

- FastAPI backend
- React frontend
- LangGraph-style agent orchestration
- SQLite FTS/BM25 retrieval with optional Qdrant vector hybrid retrieval
- OpenRouter, Ollama, and Gemini provider abstraction
- Obsidian as curated knowledge source
- n8n for surrounding automation
- Structured logging
- Health and readiness endpoints
- Docker and Cloud Run deployment path
- Verifier-backed citations and confidence-aware answers

### Out of Scope

- Enterprise auth and multi-tenancy
- Kubernetes, Terraform, Pub/Sub, BigQuery, Firestore
- Real payment rails or banking integrations
- Production-scale MLOps

## User-Facing Behavior

- Upload and index legal/regulatory PDFs
- Sync curated markdown knowledge from Obsidian
- Ask questions and receive citation-backed answers
- Inspect retrieval trace, provider used, and confidence/verifier output
- Switch generation provider between OpenRouter, Ollama, and Gemini

## Data Model

- `documents`: source files and notes
- `chunks`: retrievable text units with metadata
- `entities`: normalized entity records and aliases
- `events`: temporal/event records for timeline-style reasoning
- `relations`: graph-style edges between entities/events
- `conversations`: user query, answer, citations, provider, confidence
- `jobs`: ingestion, sync, and retry workflow records

## Interface Contracts

- `POST /chat`
- `POST /documents/upload`
- `POST /index/obsidian-sync`
- `GET /documents`
- `GET /health`
- `GET /ready`

## Architecture Decisions

- Keep runtime orchestration in code, not n8n.
- Use n8n around ingestion, sync, retries, and operational workflows.
- Use provider abstraction so Gemini, OpenRouter, and Ollama are interchangeable at the API layer.
- Use SQLite as the local-first metadata layer.
- Use SQLite FTS/BM25 as the always-on retrieval fallback.
- Use Qdrant as an optional vector store when enabled, backed by Ollama semantic embeddings or deterministic local hashing fallback vectors.
- Use `EMBEDDING_PROVIDER=ollama` as the default semantic embedding path.
- Keep Cloud Run support narrow: one backend container, externalized env vars, optional external Qdrant.
- Missing optional providers must degrade cleanly.

## Constraints

- Self-hosted friendly first
- Resume-credible without fake enterprise complexity
- Reference repo is read-only inspiration, not active runtime
- Claims in docs must distinguish implemented vs planned work

## Ordered Phases

### Phase 1 - Project Scaffold

- Create real LexLedgerAI project structure
- Establish backend, frontend, docs, env, Docker files

### Phase 2 - Core Runtime

- FastAPI app
- SQLite metadata layer
- SQLite FTS/BM25 retrieval
- Optional Qdrant vector retrieval when enabled
- Structured logging and health/readiness

### Phase 3 - Provider Layer

- OpenRouter provider
- Ollama provider
- Gemini provider
- Provider factory and runtime selection

### Phase 4 - Ingestion and Retrieval

- PDF parsing
- Chunking
- SQLite FTS/BM25 retrieval
- Hybrid SQLite FTS + Qdrant vector retrieval when Qdrant is enabled and reachable
- Obsidian sync hooks

### Phase 5 - Agentic Workspace

- Planner, retriever, reasoner, verifier flow
- Citations
- Confidence handling
- Retrieval trace output

### Phase 6 - Deployment and Polish

- Docker path
- Cloud Run docs
- README provider matrix
- Resume/demo polish

### Phase 7 - Embeddings and Qdrant Hybrid Retrieval

- Deterministic local hashing embeddings
- Qdrant collection management and vector upsert during indexing
- Hybrid Qdrant vector + SQLite FTS retrieval with RRF fusion
- SQLite FTS fallback when Qdrant is disabled or unavailable

### Phase 8 - Semantic Embeddings

- Ollama embedding provider using `POST /api/embed`
- `EMBEDDING_MODEL` and `EMBEDDING_DIM` configuration for model-specific vectors
- Health/readiness exposure for embedding provider, model, dimension, and vector-search availability
- SQLite FTS fallback when Ollama embeddings or Qdrant are unavailable

## Acceptance Criteria

- Backend runs locally
- Retrieval uses SQLite FTS/BM25 over indexed chunks and can fuse Qdrant vector results when Qdrant is enabled
- Qdrant vector retrieval is documented as using Ollama semantic embeddings when configured, with `local_hashing` preserved as a non-semantic fallback/demo mode
- Provider switching works for OpenRouter, Ollama, and Gemini generation
- Answers include citations and verifier-backed metadata
- `/health` and `/ready` return structured results
- Logs are structured and include request/provider/retrieval/confidence metrics
- Docker build works or limitations are documented
- Cloud Run deploy path is documented without overengineering

## Risks

- Entity and graph reasoning can expand scope too early
- Cloud story can become inflated if implementation stays too narrow
- Frontend could lag behind backend if auth or API shapes drift

## Mitigations

- Keep v1 narrow and honest
- Mark planned features clearly
- Build the provider/logging/health/deployment path first so claims stay defensible
