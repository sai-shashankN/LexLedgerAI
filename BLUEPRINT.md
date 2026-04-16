# LexLedgerAI - PLAN.md

## Objective

Transform the current reference implementation (Ambuj's Agentic Financial Parser) into **LexLedgerAI**: a self-hosted, agentic RAG system for financial, legal, and regulatory document intelligence. The system is a fintech/regtech portfolio project demonstrating advanced RAG architecture, multi-agent orchestration, hybrid retrieval, and operational resilience without requiring managed cloud infrastructure beyond optional model APIs.

## Scope

### In Scope
- Replace cloud-only infrastructure with self-hosted equivalents: Pinecone -> Qdrant, MongoDB/Supabase/Redis -> SQLite
- Unified model provider abstraction: OpenRouter (cloud) + Ollama (local) behind a shared interface
- Multi-agent LangGraph pipeline: Classifier -> Planner -> Retriever -> Reasoner -> Verifier -> PostProcess
- Iterative retrieval loop with explicit evidence-gap detection, re-planning, and bounded retry behavior
- Hybrid retrieval: vector (Qdrant) + keyword (SQLite FTS5) + entity index + temporal event index
- n8n automation workflows: PDF ingestion, Obsidian vault sync, failed-job retry, optional health watchdog
- Obsidian vault as a curated knowledge source indexed alongside PDFs and stored markdown snapshots
- FastAPI backend rebuilt from reference with all cloud datastore dependencies removed
- React + Vite frontend rebranded for LexLedgerAI and adapted for local session auth
- PDF parsing: PyMuPDF (fast/local) + LlamaParse (optional, higher quality fallback for complex docs)
- Langfuse observability retained from reference, but optional at runtime
- Local demo mode: v1 uses a simple session token, no OAuth

### Out of Scope
- Production-grade auth, RBAC, or multi-tenancy
- Real money movement or live trading integrations
- Enterprise compliance certification or hardened secrets management
- Large-scale distributed ingestion or multi-node serving

## Current State

The repo is a clone of Ambuj's Agentic Financial Parser (8-node LangGraph, Pinecone, MongoDB, Supabase, Redis, Google OAuth). We are rebuilding this for LexLedgerAI's architecture across 8 phases. The reference implementation remains in-tree only as a pattern reference. It must not remain on the active runtime path after the reset phases complete.

**Files to adapt (pattern is useful, implementation changes materially):**
- `app/rag/graph.py` - LangGraph `StateGraph` pattern -> rebuild for explicit multi-agent state machine
- `app/rag/chunker.py` - chunking logic -> adapt for parent/child storage and SQLite/Qdrant lifecycle
- `app/rag/parser.py` - PDF parsing -> retain PyMuPDF and optional LlamaParse fallback
- `frontend/` - React + Vite SPA -> rebrand, simplify auth, adapt API contracts
- `Dockerfile` - multi-stage build -> adapt for new stack and health checks

**Files to replace entirely:**
- `app/db/pinecone_client.py` -> `app/db/qdrant_client.py`
- `app/db/mongodb.py` -> `app/db/sqlite_client.py`
- `app/db/supabase_client.py` -> removed
- `app/api/auth.py`, `app/api/oauth.py` -> `app/api/session.py`
- `app/rag/embedder.py` -> provider-backed embedding adapter
- `app/rag/routes.py` -> new retrieval / chat / job APIs
- `app/rag/sync.py` -> Obsidian vault sync and file change detection

**Files to create:**
- `app/providers/` - model provider abstraction (OpenRouter + Ollama)
- `app/db/fts_client.py` - SQLite FTS5 maintenance and keyword retrieval
- `app/rag/retrieval/` - vector, keyword, entity, temporal strategies + fusion
- `app/rag/agents/` - classifier, planner, retriever, reasoner, verifier, postprocess
- `app/rag/indexer.py` - parse -> chunk -> embed -> persist orchestration with transactional boundaries
- `app/rag/entities.py` - entity/event extraction helpers and sync logic
- `n8n/workflows/` - n8n workflow JSON definitions
- `docker-compose.yml` - app + Qdrant, with optional n8n profile

## Architecture Decisions

### Storage Split
- SQLite is the source of truth for document metadata, chunk text, chunk lifecycle, job tracking, conversations, entities, events, and provider runtime metadata.
- Qdrant stores embeddings only. Every Qdrant point must be traceable to an active SQLite chunk row.
- FTS5 indexes active chunk text only. Deleted or superseded chunks must be removed from FTS5 in the same logical operation that updates chunk lifecycle.
- `documents.active_revision_id` is an application-managed pointer because SQLite circular foreign keys are awkward here. The app must only point it at a revision with `status='active'` for the same document.

### Ingestion Consistency Model
- Ingestion is **SQLite-first, Qdrant-second**.
- A document/chunk is not considered searchable until SQLite rows, FTS rows, and Qdrant vectors are all committed successfully.
- If Qdrant upsert fails after SQLite rows are staged, the system must mark the document/job as `partial` or `failed`, keep chunks out of active retrieval, and schedule retry.
- Re-indexing is append-and-swap, not in-place mutation. Old chunks are soft-deactivated first-class, then a new active chunk set is promoted atomically.
- Obsidian deletions are archival events. If a previously indexed vault file disappears, the sync step must archive the document, deactivate chunks, delete Qdrant points, and delete FTS rows without destroying conversation history.

### Job Execution Model
- API-triggered ingest and sync create durable `jobs` rows first, then hand work to a lightweight in-process job runner for v1.
- n8n-triggered retries call back into API endpoints; n8n does not directly mutate SQLite or Qdrant.
- Job execution must be idempotent and lease-based so a crashed worker can release stuck jobs for retry.

### Local-First Runtime
- Ollama is preferred for local-first mode if reachable and the requested model exists.
- OpenRouter is optional fallback for generation when explicitly enabled and configured.
- Embedding provider can be configured independently from chat provider. Do not assume the same provider serves both.

## Data Models

All metadata is stored in SQLite. Vectors live in Qdrant. Timestamps are UTC ISO-8601 strings. IDs are UUIDv7 or UUID4 strings. JSON columns store valid JSON text and are always parsed at the application boundary.

### documents
```sql
CREATE TABLE IF NOT EXISTS documents (
  id                 TEXT PRIMARY KEY,
  source_type        TEXT NOT NULL
                     CHECK(source_type IN ('pdf', 'obsidian')),
  source_uri         TEXT NOT NULL,                  -- canonical file path / vault-relative path
  title              TEXT NOT NULL,
  mime_type          TEXT,
  file_ext           TEXT,
  hash               TEXT NOT NULL,                  -- SHA-256 of normalized source bytes
  source_version     TEXT,                           -- optional external revision / mtime fingerprint
  size_bytes         INTEGER,
  parse_version      TEXT NOT NULL,                  -- parser/chunker schema version for re-index invalidation
  ingest_strategy    TEXT NOT NULL DEFAULT 'local'
                     CHECK(ingest_strategy IN ('local','llamaparse_fallback')),
  status             TEXT NOT NULL DEFAULT 'pending'
                     CHECK(status IN ('pending','processing','indexed','partial','failed','archived')),
  error_code         TEXT,
  error_message      TEXT,
  active_revision_id TEXT,                           -- current active logical revision in document_revisions
  created_at         TEXT NOT NULL,
  updated_at         TEXT NOT NULL,
  indexed_at         TEXT,
  deleted_at         TEXT,                           -- soft delete for document-level removal
  UNIQUE(source_type, source_uri)
);
CREATE INDEX IF NOT EXISTS idx_documents_status_created ON documents(status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_documents_source_type_status ON documents(source_type, status);
CREATE INDEX IF NOT EXISTS idx_documents_active_revision ON documents(active_revision_id);
CREATE INDEX IF NOT EXISTS idx_documents_hash_parse_version ON documents(hash, parse_version);
```

### document_revisions
```sql
CREATE TABLE IF NOT EXISTS document_revisions (
  id               TEXT PRIMARY KEY,
  document_id      TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  revision_number  INTEGER NOT NULL,
  content_hash     TEXT NOT NULL,
  parse_version    TEXT NOT NULL,
  chunk_count      INTEGER NOT NULL DEFAULT 0,
  status           TEXT NOT NULL
                   CHECK(status IN ('staged','active','superseded','failed')),
  created_at       TEXT NOT NULL,
  activated_at     TEXT,
  superseded_at    TEXT,
  UNIQUE(document_id, revision_number)
);
CREATE INDEX IF NOT EXISTS idx_doc_revisions_document_status ON document_revisions(document_id, status);
```

### chunks
```sql
CREATE TABLE IF NOT EXISTS chunks (
  id                TEXT PRIMARY KEY,
  revision_id       TEXT NOT NULL REFERENCES document_revisions(id) ON DELETE CASCADE,
  document_id       TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  parent_chunk_id   TEXT REFERENCES chunks(id) ON DELETE CASCADE,
  chunk_level       TEXT NOT NULL
                    CHECK(chunk_level IN ('parent','child')),
  chunk_index       INTEGER NOT NULL,
  token_count       INTEGER NOT NULL,
  char_count        INTEGER NOT NULL,
  text              TEXT NOT NULL,
  text_preview      TEXT NOT NULL,
  page_start        INTEGER,
  page_end          INTEGER,
  section_path      TEXT,                            -- normalized section breadcrumb
  metadata_json     TEXT NOT NULL,                  -- JSON: headings, tables, parser provenance, etc.
  embedding_id      TEXT,                           -- Qdrant point UUID; nullable until vectorized
  embedding_model   TEXT,
  is_active         INTEGER NOT NULL DEFAULT 1
                    CHECK(is_active IN (0,1)),
  created_at        TEXT NOT NULL,
  deleted_at        TEXT,
  UNIQUE(revision_id, chunk_index, chunk_level)
);
CREATE INDEX IF NOT EXISTS idx_chunks_document_active ON chunks(document_id, is_active, chunk_level, chunk_index);
CREATE INDEX IF NOT EXISTS idx_chunks_revision_active ON chunks(revision_id, is_active);
CREATE INDEX IF NOT EXISTS idx_chunks_parent_active ON chunks(parent_chunk_id, is_active);
CREATE INDEX IF NOT EXISTS idx_chunks_embedding_active ON chunks(embedding_id, is_active);
```

### chunks_fts
```sql
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
  chunk_id UNINDEXED,
  document_id UNINDEXED,
  title,
  text,
  section_path,
  content='',
  tokenize='unicode61 remove_diacritics 1'
);
```

**FTS sync contract**
- Maintain `chunks_fts` manually from application code, not via implicit content table behavior.
- Insert only active child chunks plus optional parent headings/title fields.
- On re-index, delete prior active rows for the document before promoting the new revision.
- On chunk soft-delete, remove the FTS row in the same unit of work.

### entities
```sql
CREATE TABLE IF NOT EXISTS entities (
  id              TEXT PRIMARY KEY,
  canonical_name  TEXT NOT NULL,
  normalized_name TEXT NOT NULL,
  entity_type     TEXT NOT NULL
                  CHECK(entity_type IN ('person','org','law','scheme','date','amount','location','regulator','instrument')),
  aliases_json    TEXT NOT NULL DEFAULT '[]',
  attributes_json TEXT NOT NULL DEFAULT '{}',
  confidence      REAL NOT NULL DEFAULT 0.0,
  first_seen_at   TEXT NOT NULL,
  last_seen_at    TEXT NOT NULL,
  created_at      TEXT NOT NULL,
  updated_at      TEXT NOT NULL,
  UNIQUE(normalized_name, entity_type)
);
CREATE INDEX IF NOT EXISTS idx_entities_type_name ON entities(entity_type, normalized_name);
```

### entity_aliases
```sql
CREATE TABLE IF NOT EXISTS entity_aliases (
  id              TEXT PRIMARY KEY,
  entity_id       TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
  alias           TEXT NOT NULL,
  normalized_alias TEXT NOT NULL,
  alias_type      TEXT NOT NULL DEFAULT 'derived'
                  CHECK(alias_type IN ('canonical','exact','derived','llm_extracted')),
  created_at      TEXT NOT NULL,
  UNIQUE(entity_id, normalized_alias)
);
CREATE INDEX IF NOT EXISTS idx_entity_aliases_lookup ON entity_aliases(normalized_alias);
```

### entity_mentions
```sql
CREATE TABLE IF NOT EXISTS entity_mentions (
  id           TEXT PRIMARY KEY,
  entity_id    TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
  chunk_id     TEXT NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
  mention_text TEXT NOT NULL,
  start_char   INTEGER,
  end_char     INTEGER,
  confidence   REAL NOT NULL DEFAULT 0.0,
  created_at   TEXT NOT NULL,
  UNIQUE(entity_id, chunk_id, mention_text, start_char, end_char)
);
CREATE INDEX IF NOT EXISTS idx_entity_mentions_entity ON entity_mentions(entity_id);
CREATE INDEX IF NOT EXISTS idx_entity_mentions_chunk ON entity_mentions(chunk_id);
```

### events
```sql
CREATE TABLE IF NOT EXISTS events (
  id                 TEXT PRIMARY KEY,
  event_type         TEXT NOT NULL,
  label              TEXT NOT NULL,
  summary            TEXT,
  event_date_start   TEXT,                          -- ISO date lower bound
  event_date_end     TEXT,                          -- ISO date upper bound
  temporal_precision TEXT
                     CHECK(temporal_precision IN ('year','month','day','range','unknown')),
  sort_date          TEXT,                          -- normalized sortable key for retrieval
  confidence         REAL NOT NULL DEFAULT 0.0,
  attributes_json    TEXT NOT NULL DEFAULT '{}',
  created_at         TEXT NOT NULL,
  updated_at         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_sort_date ON events(sort_date);
CREATE INDEX IF NOT EXISTS idx_events_type_date ON events(event_type, sort_date);
```

### event_entities
```sql
CREATE TABLE IF NOT EXISTS event_entities (
  event_id   TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  entity_id  TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
  role       TEXT,                                 -- issuer, regulator, beneficiary, etc.
  PRIMARY KEY (event_id, entity_id, role)
);
```

### event_mentions
```sql
CREATE TABLE IF NOT EXISTS event_mentions (
  id          TEXT PRIMARY KEY,
  event_id    TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  chunk_id    TEXT NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
  created_at  TEXT NOT NULL,
  UNIQUE(event_id, chunk_id)
);
CREATE INDEX IF NOT EXISTS idx_event_mentions_event ON event_mentions(event_id);
CREATE INDEX IF NOT EXISTS idx_event_mentions_chunk ON event_mentions(chunk_id);
```

### conversations
```sql
CREATE TABLE IF NOT EXISTS conversations (
  id                    TEXT PRIMARY KEY,
  session_id            TEXT NOT NULL,
  user_query            TEXT NOT NULL,
  normalized_query      TEXT NOT NULL,
  answer                TEXT NOT NULL,
  answer_format         TEXT NOT NULL DEFAULT 'text'
                        CHECK(answer_format IN ('text','markdown')),
  citations_json        TEXT NOT NULL DEFAULT '[]',
  contradictions_json   TEXT NOT NULL DEFAULT '[]',
  retrieval_debug_json  TEXT NOT NULL DEFAULT '{}',
  provider              TEXT NOT NULL
                        CHECK(provider IN ('openrouter','ollama')),
  model                 TEXT NOT NULL,
  confidence            REAL,
  latency_ms            INTEGER,
  tokens_prompt         INTEGER,
  tokens_completion     INTEGER,
  is_fallback           INTEGER NOT NULL DEFAULT 0
                        CHECK(is_fallback IN (0,1)),
  status                TEXT NOT NULL DEFAULT 'completed'
                        CHECK(status IN ('completed','failed','rejected')),
  created_at            TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_conv_session_created ON conversations(session_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_conv_created ON conversations(created_at DESC);
```

### sessions
```sql
CREATE TABLE IF NOT EXISTS sessions (
  id               TEXT PRIMARY KEY,
  created_at       TEXT NOT NULL,
  last_seen_at     TEXT NOT NULL,
  user_agent       TEXT,
  client_ip_hash   TEXT,                           -- hashed for privacy; optional
  preferences_json TEXT NOT NULL DEFAULT '{}',
  is_active        INTEGER NOT NULL DEFAULT 1
                   CHECK(is_active IN (0,1))
);
CREATE INDEX IF NOT EXISTS idx_sessions_last_seen ON sessions(last_seen_at DESC);
```

### jobs
```sql
CREATE TABLE IF NOT EXISTS jobs (
  id              TEXT PRIMARY KEY,
  workflow_type   TEXT NOT NULL
                  CHECK(workflow_type IN ('pdf_ingest','obsidian_sync','reindex_document','retry_failed_job','health_check')),
  trigger_type    TEXT NOT NULL
                  CHECK(trigger_type IN ('api','n8n_webhook','n8n_schedule','manual','startup_recovery')),
  status          TEXT NOT NULL DEFAULT 'pending'
                  CHECK(status IN ('pending','running','retryable','done','failed','cancelled')),
  target_type     TEXT,                            -- document, vault, system
  target_id       TEXT,
  attempt_count   INTEGER NOT NULL DEFAULT 0,
  max_attempts    INTEGER NOT NULL DEFAULT 3,
  idempotency_key TEXT,
  payload_json    TEXT NOT NULL DEFAULT '{}',
  result_json     TEXT NOT NULL DEFAULT '{}',
  error_code      TEXT,
  error_message   TEXT,
  locked_by       TEXT,
  lock_expires_at TEXT,
  started_at      TEXT,
  finished_at     TEXT,
  next_retry_at   TEXT,
  created_at      TEXT NOT NULL,
  updated_at      TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_idempotency ON jobs(idempotency_key) WHERE idempotency_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_jobs_status_retry ON jobs(status, next_retry_at);
CREATE INDEX IF NOT EXISTS idx_jobs_target ON jobs(target_type, target_id);
```

### schema_migrations
```sql
CREATE TABLE IF NOT EXISTS schema_migrations (
  version      TEXT PRIMARY KEY,
  applied_at   TEXT NOT NULL,
  description  TEXT NOT NULL
);
```

### provider_runtime
```sql
CREATE TABLE IF NOT EXISTS provider_runtime (
  provider_name       TEXT PRIMARY KEY,
  enabled             INTEGER NOT NULL DEFAULT 1
                      CHECK(enabled IN (0,1)),
  base_url            TEXT,
  default_chat_model  TEXT,
  default_embed_model TEXT,
  health_status       TEXT NOT NULL DEFAULT 'unknown'
                      CHECK(health_status IN ('unknown','healthy','degraded','unreachable')),
  last_checked_at     TEXT,
  metadata_json       TEXT NOT NULL DEFAULT '{}'
);
```

## Interface Contracts

### Model Provider Protocol
```python
# app/providers/base.py
from typing import Any, Iterator, Protocol, runtime_checkable

class CompletionResult(dict): ...
class EmbeddingResult(dict): ...

@runtime_checkable
class ModelProvider(Protocol):
    provider_name: str

    def healthcheck(self) -> dict[str, Any]: ...

    def complete(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int | None = None,
        json_mode: bool = False,
        timeout_s: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> CompletionResult: ...

    def stream(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int | None = None,
        timeout_s: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Iterator[str]: ...

    def embed(
        self,
        *,
        texts: list[str],
        model: str | None = None,
        input_type: str = 'passage',   # passage | query
        truncate_dim: int | None = 256,
        timeout_s: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> EmbeddingResult: ...
```

**Provider contract requirements**
- `complete()` returns at minimum: `{"text": str, "model": str, "provider": str, "usage": dict}`
- `embed()` returns at minimum: `{"vectors": list[list[float]], "model": str, "provider": str, "dimensions": int}`
- Unknown provider, unreachable provider, model-not-found, timeout, and malformed-response errors must raise typed exceptions from `app/providers/errors.py`
- `healthcheck()` must not throw on common connectivity failure; it returns structured degraded status

### Parsed and Chunked Types
```python
# app/rag/types.py
from typing import TypedDict, NotRequired

class ParsedPage(TypedDict):
    page_number: int
    text: str
    chars: int
    metadata: dict

class ChunkRecord(TypedDict):
    id: str
    revision_id: str
    document_id: str
    parent_chunk_id: str | None
    chunk_level: str
    chunk_index: int
    token_count: int
    char_count: int
    text: str
    text_preview: str
    page_start: int | None
    page_end: int | None
    section_path: str | None
    metadata_json: str
    embedding_id: NotRequired[str | None]
```

### Retrieval Result Type
```python
# app/rag/retrieval/types.py
from typing import TypedDict

class RetrievalResult(TypedDict):
    chunk_id: str
    document_id: str
    revision_id: str
    text: str
    text_preview: str
    score: float                    # 0.0 - 1.0 normalized after strategy scoring
    raw_score: float
    strategy: str                   # vector | keyword | entity | temporal
    source_title: str
    source_uri: str
    page_start: int | None
    page_end: int | None
    parent_chunk_id: str | None
    chunk_level: str
    section_path: str | None
    metadata: dict
```

### Multi-Agent State
```python
# app/rag/graph.py
from typing import Any, Literal, TypedDict

class AgentState(TypedDict):
    user_query: str
    normalized_query: str
    session_id: str
    provider: Literal['openrouter', 'ollama']
    generation_model: str | None
    embedding_provider: Literal['openrouter', 'ollama'] | None
    embedding_model: str | None
    chat_history: list[dict[str, str]]
    request_id: str
    started_at: str

    query_type: Literal['abusive', 'greeting', 'vague', 'rag']
    fallback_reason: str | None
    is_fallback: bool
    error: str | None

    planner_notes: str | None
    sub_queries: list[str]
    retrieval_plan: dict[str, Any]
    retrieval_filters: dict[str, Any]
    must_have_evidence: list[str]

    retrieved_chunks: list[RetrievalResult]
    retrieval_debug: dict[str, Any]
    evidence_gaps: list[str]
    evidence_gap_status: Literal['none', 'partial', 'critical']
    attempted_gap_queries: list[str]

    draft_answer: str
    citations: list[dict[str, Any]]
    verifier_notes: str | None
    contradictions: list[str]
    final_answer: str
    confidence: float

    iteration: int
    max_iterations: int
    max_chunks_per_query: int
```

### Evidence-Gap Contract
```python
# app/rag/agents/retriever.py
class EvidenceGapResult(TypedDict):
    status: Literal['none', 'partial', 'critical']
    gaps: list[str]                 # concrete missing facts, dates, entities, or citations
    followup_queries: list[str]     # bounded list of new targeted retrieval queries
    rationale: str
```

**Retriever evidence-gap rules**
- Gaps are detected from explicit answer requirements, not generic "maybe needs more context" wording.
- A gap is `critical` if any user-required fact cannot be supported by retrieved evidence.
- A gap is `partial` if there is evidence for some but not all sub-questions.
- `followup_queries` must be deduplicated, capped at 3 per iteration, and each query must map to at least one named gap.
- If a re-retrieval iteration returns no new chunk IDs, the loop stops early and records that retrieval saturation was reached.
- Loop behavior:
  1. Retriever executes current plan.
  2. Gap detector outputs `EvidenceGapResult`.
  3. If `status='none'`, continue to Reasoner.
  4. If `status in {'partial','critical'}` and `iteration < max_iterations`, retriever appends `followup_queries`, tightens filters, increments `iteration`, and re-runs.
  5. If still unresolved at `max_iterations`, Reasoner must answer with explicit uncertainty and limited scope, and Verifier must downgrade confidence.
- Follow-up queries must be targeted, not full restatements of the original query.

### API Endpoints
```text
POST /api/chat
  Body:
    {
      "query": str,
      "provider": "openrouter"|"ollama",
      "session_id": str | null,
      "generation_model": str | null,
      "embedding_provider": "openrouter"|"ollama" | null,
      "embedding_model": str | null,
      "max_iterations": int | null
    }
  Returns:
    {
      "answer": str,
      "sources": list,
      "confidence": float,
      "contradictions": list[str],
      "latency_ms": int,
      "session_id": str,
      "request_id": str,
      "is_fallback": bool,
      "fallback_reason": str | null
    }

POST /api/chat/stream
  Body: same as /api/chat
  Returns: SSE with events:
    - token
    - retrieval_debug
    - final
    - error

POST /api/documents/upload
  Body: multipart form
    - file: PDF
    - title: str | null
    - provider: "openrouter"|"ollama" | null
    - force_reindex: bool = false
  Returns:
    {
      "job_id": str,
      "document_id": str,
      "status": "pending"|"processing"|"indexed"|"partial"|"failed",
      "deduplicated": bool
    }

POST /api/index/sync
  Body:
    {
      "vault_path": str,
      "provider": "openrouter"|"ollama" | null,
      "force_reindex": bool = false
    }
  Returns: {"job_id": str, "status": str}

DELETE /api/documents/{document_id}
  Query:
    hard_delete?: bool = false
  Returns:
    {
      "document_id": str,
      "status": "archived"|"deleted"
    }

GET /api/documents
  Query:
    status?: str
    source_type?: str
    limit?: int
    offset?: int
  Returns:
    {
      "items": list[{id, title, source_type, status, indexed_at, updated_at}],
      "total": int
    }

GET /api/jobs
  Query:
    status?: str
    workflow_type?: str
    limit?: int
  Returns: {"items": list[...], "total": int}

POST /api/jobs/{job_id}/retry
  Returns: {"job_id": str, "status": str}

GET /health
  Returns:
    {
      "status": "ok"|"degraded",
      "sqlite": {...},
      "qdrant": {...},
      "providers": {...},
      "langfuse": {...},
      "timestamp": str
    }

GET /ready
  Returns 200 only when SQLite schema is ready and Qdrant collection exists.
```

## Runtime Constraints and Failure Modes

1. Qdrant runs via Docker and is required for vector retrieval. If Qdrant is down, chat may continue in degraded keyword-only mode only if explicitly enabled by config.
2. SQLite lives at `data/lexledger.db`; the parent directory must be writable by the app container and local process.
3. FTS5 must be available in the Python SQLite build. Startup must fail fast with a clear error if not available.
4. Ollama may be absent. The app must detect this on startup and expose degraded health rather than crash if OpenRouter is available.
5. OpenRouter may be absent. If neither OpenRouter nor Ollama is reachable for the requested operation, the request fails with a typed provider-unavailable error.
6. Embedding model dimensionality must match the Qdrant collection. Startup must validate configured embedding dimensions and refuse mismatched writes.
7. Cold start must create SQLite schema, validate FTS5, create/validate Qdrant collection, and populate `provider_runtime`.
8. Langfuse is optional. Missing Langfuse credentials must disable tracing, not block app startup.
9. n8n is external. Python code must not depend on n8n availability to serve chat or upload requests.
10. LlamaParse is optional. If unavailable, parsing must fall back to PyMuPDF and record that fallback in document metadata.
11. All ingestion operations must be idempotent by hash + parse_version + source_uri semantics.
12. All filesystem-triggered workflows assume self-hosted persistent volumes. The plan does not assume cloud object storage.
13. Local file ingestion requires mounted writable directories for uploads, raw PDFs, and the SQLite file; these paths must be configurable and created at startup if absent.
14. Startup must verify that the schema version expected by code is present in `schema_migrations`; incompatible schemas fail fast instead of silently running.

## Phase Ordering Notes

Dependencies that must be respected:
- Phase 1 must deliver the full SQLite schema, job APIs, health/readiness primitives, and Qdrant lifecycle because every later phase assumes them.
- Phase 2 must include typed provider errors and health checks before ingestion or graph work; otherwise Phase 3 and Phase 5 cannot handle degraded runtime correctly.
- Phase 3 must persist entities/events extraction hooks or at least schema population stubs before Phase 4; otherwise entity and temporal retrieval cannot be validated.
- Phase 4 must expose deterministic retrieval debug output before Phase 5; otherwise verifier and eval work cannot inspect retrieval quality.
- Phase 7 depends on Phase 1 job endpoints and Phase 3/4 ingestion semantics; it cannot be treated as purely external wiring.
- Phase 8 evals depend on the iterative retrieval loop from Phase 5 and real workflow behavior from Phase 7.

---

## Phases

### Phase 1 - Infrastructure Reset

**Goal**: Remove all cloud-only dependencies. Stand up SQLite, Qdrant, readiness/health endpoints, job tracking, and a simple session model.

**Deliverables**:
1. `app/core/config.py` - updated settings: SQLite path, Qdrant host/port/collection, provider defaults, feature flags (`ALLOW_KEYWORD_ONLY_DEGRADED_MODE`, `ENABLE_LANGFUSE`, `ENABLE_LLAMAPARSE`)
2. `app/core/constants.py` - updated constants: collection name, default embedding dims, chunking defaults, parser version, retry defaults
3. `app/db/sqlite_client.py` - connection manager, pragmas, transaction helpers, `init_db()` that creates all tables and indexes in this plan
4. `app/db/qdrant_client.py` - wrapper: `init_collection`, `assert_collection_dimensions`, `upsert_points`, `query_points`, `delete_points`, `healthcheck`
5. `app/db/fts_client.py` - manual FTS maintenance helpers: `upsert_chunk_rows`, `delete_document_rows`, `search`, `vacuum_if_needed`
6. `app/api/session.py` - demo session middleware and helper routes; creates/refreshes session UUID cookie and persists `sessions` row
7. `app/api/jobs.py` - `GET /api/jobs`, `POST /api/jobs/{id}/retry`
8. `app/services/job_runner.py` - lightweight in-process executor for API-created ingest/sync jobs with lease renewal and retry handoff
9. `app/main.py` - updated lifespan: SQLite init, migration/version check, FTS validation, Qdrant init/validation, provider health snapshot, readiness registration
10. `requirements.txt` - remove all replaced cloud deps, add `qdrant-client`, keep minimal runtime deps required by the new architecture
11. `docker-compose.yml` - app + Qdrant services, persistent volume mounts, healthchecks; optional `profiles: ["automation"]` for n8n
12. Delete runtime references to: `app/db/pinecone_client.py`, `app/db/mongodb.py`, `app/db/supabase_client.py`, `app/api/auth.py`, `app/api/oauth.py`

**Acceptance Criteria**:
- `python -m compileall app/` exits without error
- `init_db()` creates every table and index listed in this plan, including `document_revisions`, `entity_aliases`, `entity_mentions`, `event_mentions`, `sessions`, `provider_runtime`, and `schema_migrations`
- Startup fails fast with a clear error if FTS5 is unavailable
- Startup fails fast on schema version mismatch
- `GET /health` returns component-level health and `GET /ready` only returns 200 after SQLite schema and Qdrant collection are ready
- No import references remain to `pinecone`, `motor`, `supabase`, `upstash_redis`, `Authlib`, `PyJWT`
- `docker compose config` validates without error
- Qdrant healthcheck and collection-dimension validation are executed during startup
- API-created ingest jobs can transition `pending -> running -> done|retryable|failed` without n8n being present

### Phase 2 - Provider Abstraction

**Goal**: Unified OpenRouter + Ollama interface behind a single protocol with explicit error handling, health checks, and independent embedding/generation configuration.

**Deliverables**:
1. `app/providers/__init__.py`
2. `app/providers/base.py` - `ModelProvider` protocol and result types
3. `app/providers/errors.py` - typed exceptions: `ProviderUnavailableError`, `ProviderTimeoutError`, `ModelNotFoundError`, `ProviderResponseError`
4. `app/providers/openrouter.py` - OpenRouter provider using `httpx`, including chat, stream, embed, and healthcheck
5. `app/providers/ollama.py` - Ollama provider for chat, stream, embed, and healthcheck
6. `app/providers/factory.py` - `get_provider(name: str, role: str = "chat") -> ModelProvider`
7. `app/providers/registry.py` - optional runtime helper that resolves configured defaults and updates `provider_runtime`

**Acceptance Criteria**:
- `python -m compileall app/providers/` exits without error
- `isinstance(provider, ModelProvider)` passes for both providers via `@runtime_checkable`
- `get_provider("openrouter")` and `get_provider("ollama")` return working instances; unknown provider raises `ValueError`
- Provider exceptions are typed and preserved through API error responses
- `healthcheck()` returns structured degraded/unreachable states instead of crashing on connection failure
- Embedding result includes reported dimensions and dimension mismatch is detectable before Qdrant writes

### Phase 3 - Ingestion Pipeline

**Goal**: PDF upload and Obsidian sync -> parse -> chunk -> embed -> persist to SQLite/Qdrant/FTS with re-index safety, job tracking, and recoverable failure states.

**Deliverables**:
1. `app/rag/types.py` - `ParsedPage`, `ChunkRecord`, and related ingestion types
2. `app/rag/parser.py` - `parse_pdf(path, *, allow_llamaparse_fallback: bool) -> list[ParsedPage]`
3. `app/rag/chunker.py` - `chunk_document(pages, *, document_id, revision_id, parent_tokens=512, child_tokens=128) -> list[ChunkRecord]`
4. `app/rag/embedder.py` - `embed_chunks(chunks, *, provider_name, model=None, batch_size=...) -> EmbeddingResult`
5. `app/rag/entities.py` - `extract_entities_and_events(chunks) -> dict` with safe stub implementation if extraction is deferred
6. `app/rag/indexer.py` - orchestrates document create/update, revision staging, chunk staging, embeddings, Qdrant upsert, FTS sync, entity/event sync, status promotion, and archive cleanup
7. `app/rag/sync.py` - `sync_obsidian(vault_path, *, provider_name, force_reindex=False, archive_missing=True) -> dict`
8. `app/api/upload.py` - upload endpoint creates a tracked job, performs hash/dedup logic, supports `force_reindex`
9. `app/rag/routes.py` - `POST /api/index/sync`, `GET /api/documents`, `DELETE /api/documents/{id}`

**Required ingestion semantics**:
- Dedup is by `(source_type, source_uri)` for source identity and `(hash, parse_version)` for content identity.
- Identical content arriving from a different `source_uri` is allowed; content-hash matches inform reuse/dedup decisions but do not violate schema constraints by themselves.
- Re-index creates a new `document_revisions` row and new chunk set. Old chunks are marked inactive and removed from FTS after the new revision is successfully promoted.
- If Qdrant fails, revision remains `failed` or `staged`, document status becomes `partial` or `failed`, and old active revision remains queryable.
- If entity/event extraction is not fully implemented yet, the pipeline must store deterministic no-op output so later retrieval contracts remain stable.
- Obsidian sync must detect deleted or moved files. Missing files are archived by default rather than hard-deleted.
- Archive/delete behavior must remove active FTS rows and Qdrant points for that document revision while preserving conversation history and job audit data.

**Acceptance Criteria**:
- `python -m compileall app/rag/` exits without error
- Uploading a test PDF creates a `jobs` row, a `documents` row, a `document_revisions` row, multiple `chunks` rows, and Qdrant points
- Re-uploading the identical file without `force_reindex` returns the existing `document_id` and does not duplicate active revisions
- Re-uploading changed content for the same source creates a new revision, deactivates old chunks only after successful promotion, and removes old FTS rows
- Simulated Qdrant failure leaves the prior active revision intact and marks the job/document as recoverable failure
- Deleting or archiving a document removes it from active retrieval, FTS, and Qdrant without breaking conversation history
- Obsidian sync archives a previously indexed note if the file disappears from the vault scan
- `GET /api/documents` supports pagination and status filtering
- `fts_client.search("Section 80C")` returns active chunks only

### Phase 4 - Hybrid Retrieval

**Goal**: Four retrieval paths (vector, keyword, entity, temporal) plus deterministic fusion, filters, and debug output sufficient for agent reasoning and evaluation.

**Deliverables**:
1. `app/rag/retrieval/types.py` - `RetrievalResult`
2. `app/rag/retrieval/vector.py` - `vector_retrieve(query_vec, *, top_k, filters) -> list[RetrievalResult]`
3. `app/rag/retrieval/keyword.py` - `keyword_retrieve(query, *, top_k, filters) -> list[RetrievalResult]`
4. `app/rag/retrieval/entity.py` - `entity_retrieve(entity_name, *, top_k, filters) -> list[RetrievalResult]`
5. `app/rag/retrieval/temporal.py` - `temporal_retrieve(time_range, *, top_k, filters) -> list[RetrievalResult]`
6. `app/rag/retrieval/fusion.py` - `hybrid_retrieve(query, *, embed_fn, strategies, filters, top_k, debug=False) -> tuple[list[RetrievalResult], dict]`
7. `app/rag/retrieval/__init__.py` - exports

**Required retrieval semantics**:
- All retrieval paths must join back to active child chunks only unless explicitly configured otherwise.
- Filters must support at minimum: `document_ids`, `source_type`, `date_from`, `date_to`, and `entity_types`.
- Fusion must normalize per-strategy scores before weighting.
- Parent-child dedup must prefer the highest-scored child, but preserve parent metadata for context packing.
- Retrieval debug output must include per-strategy counts, score ranges, dropped duplicates, applied filters, and timing.

**Acceptance Criteria**:
- `python -m compileall app/rag/retrieval/` exits without error
- Each retriever returns results ordered by descending normalized score
- `keyword_retrieve("Section 80C")` returns chunks containing the phrase or its FTS equivalent match
- `entity_retrieve()` uses `entities`, `entity_aliases`, and `entity_mentions`; `temporal_retrieve()` uses `events` plus `event_mentions`
- `hybrid_retrieve()` returns no duplicate active `chunk_id` values and includes debug metadata
- Weighting logic is deterministic and documented for all enabled strategy combinations
- Retrieval tests cover empty-result, filtered-result, and degraded-mode scenarios

### Phase 5 - Multi-Agent Graph

**Goal**: Replace the reference graph with a clean 4-agent reasoning core plus guardrails, post-processing, and explicitly specified evidence-gap iteration.

**Nodes**:
1. **Classifier** - rule-based first, LLM fallback for ambiguous cases
2. **Planner** - query decomposition, retrieval strategy selection, filter hints, must-have evidence extraction
3. **Retriever** - executes retrieval plan, emits retrieval debug, detects evidence gaps, loops when needed
4. **Reasoner** - synthesizes answer from retrieved evidence and must cite claims
5. **Verifier** - contradiction check, unsupported-claim check, confidence calibration
6. **PostProcess** - saves conversation, traces, and final metadata
7. **Reject / Greet / Fallback** - deterministic responses for non-RAG branches

**Graph Flow**:
```text
START -> Classifier
Classifier -> {reject|greet|vague -> PostProcess -> END, rag -> Planner}
Planner -> Retriever
Retriever -> {gap and iteration < max_iterations -> Retriever, else -> Reasoner}
Reasoner -> Verifier
Verifier -> PostProcess -> END
Fallback -> PostProcess -> END
```

**Deliverables**:
1. `app/rag/agents/__init__.py`
2. `app/rag/agents/classifier.py`
3. `app/rag/agents/planner.py` - `planner_node(state) -> dict`
4. `app/rag/agents/retriever.py` - `retriever_node(state) -> dict`
5. `app/rag/agents/reasoner.py` - `reasoner_node(state) -> dict`
6. `app/rag/agents/verifier.py` - `verifier_node(state) -> dict`
7. `app/rag/agents/postprocess.py`
8. `app/rag/graph.py` - `build_rag_graph()`
9. `app/rag/routes.py` - `/api/chat` and `/api/chat/stream`

**Required node contracts**:
- Planner output must include `sub_queries`, `retrieval_plan`, `retrieval_filters`, `must_have_evidence`, and optional planner notes.
- Retriever must write `retrieval_debug`, `evidence_gaps`, `evidence_gap_status`, and `attempted_gap_queries`.
- Reasoner must not introduce citations that were not retrieved.
- Verifier must explicitly check:
  - unsupported claims
  - contradiction between cited chunks
  - missing citations for material claims
  - answering beyond available evidence
- PostProcess must persist success and failure cases, not just successful answers.

**Acceptance Criteria**:
- `python -m compileall app/rag/` exits without error
- `build_rag_graph().compile()` succeeds
- A representative RAG query populates all major state fields listed in `AgentState`
- Iterative retrieval is observable in state and tests: `iteration` increments, `attempted_gap_queries` grows, and loop stops at `max_iterations`
- If evidence remains incomplete after final iteration, response includes explicit uncertainty and reduced confidence
- Conversation rows include citations, contradictions, fallback metadata, retrieval debug, and timing
- Streaming endpoint emits `final` metadata event with confidence and citations

### Phase 6 - Frontend Rebrand

**Goal**: Rebrand the frontend for LexLedgerAI, remove OAuth, and surface the additional retrieval/verifier metadata needed to inspect answers.

**Deliverables**:
1. Replace legacy branding strings with `LexLedgerAI`
2. `frontend/src/context/AuthContext.jsx` - session cookie/bootstrap only, no Google OAuth
3. `frontend/src/api/client.js` - support chat/upload/documents/jobs endpoints and stream handling
4. `frontend/src/pages/Dashboard.jsx` - show citations, confidence, contradictions, provider/model, degraded/fallback notices
5. `frontend/src/pages/Landing.jsx` - updated product positioning
6. Remove OAuth-only pages/components not needed in v1
7. `npm run build` passes

**Acceptance Criteria**:
- `npm run build` exits 0
- No Google OAuth references remain in frontend source
- Chat page renders answers, citations, contradictions, confidence, and fallback warnings
- Upload flow surfaces job status rather than pretending indexing is always immediate
- Documents page or dashboard view can list indexed/failed documents and basic status

### Phase 7 - n8n Workflows

**Goal**: Self-hosted automation workflows for ingestion, sync, and retries that match the actual API contracts and runtime constraints.

**Deliverables**:
1. `n8n/workflows/pdf_ingest.json`
2. `n8n/workflows/obsidian_sync.json`
3. `n8n/workflows/retry_failed_jobs.json`
4. `n8n/README.md`
5. Optional: `n8n/workflows/health_watchdog.json` if implemented

**Workflow requirements**:
- `pdf_ingest.json`
  - realistic self-hosted trigger: webhook upload or scheduled scan of a host-mounted inbox folder using standard n8n nodes; do not assume a native persistent folder-watch trigger exists
  - must handle multipart or binary file upload correctly
  - must create/update jobs idempotently
- `obsidian_sync.json`
  - scheduled trigger plus optional manual webhook
  - passes `vault_path`, provider override, and `force_reindex` when needed
- `retry_failed_jobs.json`
  - polls `GET /api/jobs?status=retryable` or `failed`, filters by `next_retry_at <= now`, and calls retry endpoint
- `health_watchdog.json` if present
  - optional degraded-mode alerting for Qdrant/Ollama/OpenRouter

**Acceptance Criteria**:
- Each workflow JSON parses successfully
- Workflow node types match actual n8n nodes used
- Triggers are feasible in a self-hosted local deployment and do not assume cloud SaaS connectors
- `n8n/README.md` documents mounted folders, env vars, webhook URLs, and import steps
- At least one workflow is demonstrated end-to-end against the local FastAPI app

### Phase 8 - Quality and Portfolio Polish

**Goal**: README, eval set, retrieval loop QA, and demo-ready project presentation.

**Deliverables**:
1. `README.md` - updated branding, architecture, quick start, provider configuration, degraded-mode notes, n8n usage, Obsidian sync instructions
2. `data/raw_pdf/INSTRUCTIONS.md` - updated local workflow instructions
3. `eval/questions.md` - at least 15 evaluation prompts across factual, multi-hop, temporal, contradiction, and insufficient-evidence cases
4. Prompt review and tightening in `planner.py`, `reasoner.py`, `verifier.py`
5. `PLAN.md` - phase status markers when complete

**Acceptance Criteria**:
- README explains local startup, provider prerequisites, and degraded behavior
- Eval set includes cases that should intentionally return uncertainty instead of fabricated answers
- System answers at least 10/15 eval questions correctly with citations and does not hallucinate on designated insufficient-evidence cases
- `docker compose up` starts app + Qdrant successfully
- At least one n8n workflow is exercised against the running stack

---

## Definition of Done

The project is complete when:
- A user can upload PDFs and sync an Obsidian vault into tracked jobs
- The system answers questions with visible source citations, confidence scores, and verifier contradiction notes
- The app can switch between OpenRouter and Ollama at request time for generation, with independent embedding configuration
- The system has bounded iterative retrieval with explicit evidence-gap handling and uncertainty when evidence is insufficient
- The app survives missing optional dependencies like Langfuse and LlamaParse, and degrades predictably when Ollama/OpenRouter/Qdrant are unavailable
- n8n is actively used for at least one real self-hosted automation workflow
- The system supports vector, keyword, entity, and temporal retrieval against active chunk revisions only
- The LangGraph runtime uses distinct classifier, planner, retriever, reasoner, verifier, and postprocess stages
- Re-indexing preserves prior active content until the new revision is fully promoted
- The project has a clean LexLedgerAI presentation suitable for resume and interview walkthrough
