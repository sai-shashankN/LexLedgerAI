# LexLedgerAI - BLUEPRINT

## Phase Tracker

### Phase 1 - Project Scaffold

- Status: `COMPLETE`
- Owner: Orchestrator
- Scope:
  - Create the real LexLedgerAI app outside the reference repo
  - Establish backend/frontend/docs file structure
- Acceptance:
  - Top-level project has active code directories
  - Reference repo remains untouched

### Phase 2 - Core Runtime

- Status: `COMPLETE`
- Owner: Executor
- Scope:
  - FastAPI entrypoint
  - SQLite metadata path
  - optional Qdrant vector retrieval boundary
  - structured logging
  - `/health` and `/ready`
- Acceptance:
  - App starts locally
  - Health endpoints show dependency status
  - Logs are structured JSON-style

### Phase 3 - Provider Layer

- Status: `COMPLETE`
- Owner: Executor
- Scope:
  - Gemini provider
  - OpenRouter provider
  - Ollama provider
  - provider factory/config
- Acceptance:
  - Provider selection works by config/request
  - Missing credentials degrade cleanly

### Phase 4 - Ingestion and Retrieval

- Status: `COMPLETE`
- Owner: Executor
- Scope:
  - PDF ingest
  - chunking
  - SQLite FTS/BM25
  - optional Qdrant vector retrieval path
  - Obsidian sync hooks
- Acceptance:
  - Documents can be indexed
  - SQLite FTS/BM25 retrieval returns source-backed chunks
  - Qdrant vector retrieval is implemented across Phase 7 and Phase 8

### Phase 5 - Agentic Workspace

- Status: `COMPLETE`
- Owner: Executor
- Scope:
  - LangGraph-style planner/retriever/reasoner/verifier flow
  - citation-backed answers
  - confidence and verifier metadata
- Acceptance:
  - Answers include citations
  - verifier output is exposed in API response

### Phase 6 - Deployment and Polish

- Status: `COMPLETE`
- Owner: Executor
- Scope:
  - Docker path
  - Cloud Run docs
  - provider matrix docs
  - resume-credible README
- Acceptance:
  - README distinguishes implemented vs planned
  - Cloud Run backend deployment path is documented

### Phase 7 - Embeddings and Qdrant Hybrid Retrieval

- Status: `COMPLETE`
- Owner: Executor
- Scope:
  - chunk/query embeddings
  - Qdrant collection management
  - Qdrant point upsert during indexing
  - hybrid Qdrant vector + SQLite FTS retrieval
  - FTS fallback when Qdrant is disabled/unavailable
- Acceptance:
  - Upload/index creates Qdrant points when Qdrant is enabled
  - Retrieval fuses vector and FTS results with source-backed chunks
  - Chat still cites retrieved chunks
  - Optional Qdrant outages do not fail `/ready` while SQLite fallback is available
- Review:
  - GPT-5.5 reviewer found optional Qdrant readiness was too strict
  - Repair accepted after unreachable-Qdrant smoke showed `/ready` stays 200 and reports Qdrant unavailable truthfully

### Phase 8 - Semantic Embeddings

- Status: `COMPLETE`
- Owner: Executor
- Scope:
  - Add a true semantic embedding provider path for Ollama embedding models
  - Keep `local_hashing` as explicit fallback/demo mode, not the default semantic claim
  - Store/query Qdrant vectors from the selected embedding provider
  - Surface embedding provider/model/dimension in health and retrieval metadata
- Acceptance:
  - `EMBEDDING_PROVIDER=ollama` calls Ollama's embeddings API for chunk and query vectors
  - Missing/unreachable Ollama embeddings degrade to SQLite FTS fallback without crashing
  - Qdrant collection dimension mismatch is reported clearly
  - Docs and env examples describe semantic Ollama embeddings truthfully
- Review:
  - GPT-5.5 reviewer accepted Phase 8 with no repair findings
  - Orchestrator verified fake Ollama `/api/embed` plus live Qdrant smoke after setting Ollama as the default embedding provider
  - Orchestrator installed Ollama, pulled `nomic-embed-text`, and verified real Ollama 768-dimensional embeddings with live Qdrant hybrid retrieval and chat citations

## Deployment Layer Notes

- Cloud target: Cloud Run only
- No Kubernetes
- No Terraform
- No BigQuery, Pub/Sub, or Firestore unless scope changes later
- Qdrant may run locally or externally for readiness checks and vector retrieval demos
- Current retrieval is SQLite FTS/BM25 by default, with optional Qdrant vector retrieval when Qdrant is enabled and reachable
- Current semantic embeddings are provided by Ollama embedding models when `EMBEDDING_PROVIDER=ollama`
- `EMBEDDING_PROVIDER=ollama` is the default semantic embedding path
- `local_hashing` remains a deterministic non-semantic fallback/demo mode

## Logging Contract

Structured logs should include:

- `request_id`
- `event`
- `route`
- `provider`
- `model`
- `query_length`
- `retrieval_count`
- `citation_count`
- `confidence`
- `latency_ms`
- `status`
- `error`

Do not log sensitive source text in full.

## Verification Commands

- `python -m compileall app`
- backend startup/import check
- `npm run build` when frontend exists
- `docker build ...` when Dockerfile exists

## Risks and Escalation Notes

- Do not accidentally implement inside `reference-repo`
- Keep Capgemini/GCP additions narrow and truthful
- If scope starts drifting into full platform engineering, stop and re-plan
