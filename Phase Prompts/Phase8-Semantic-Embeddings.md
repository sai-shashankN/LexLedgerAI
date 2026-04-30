# Phase 8 Prompt - Semantic Embeddings

## Goal

Upgrade LexLedgerAI from demo-grade local hashing vectors to a true semantic embedding path while preserving the SQLite fallback and the existing Qdrant hybrid retrieval architecture.

Mutual-review rider: Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.

## Relevant Blueprint Section

`BLUEPRINT.md` Phase 8 - Semantic Embeddings.

## Assigned Role

Executor subagent.

## Write Scope

- `backend/app/core/qdrant.py`
- `backend/app/core/settings.py`
- `backend/app/models/health.py`
- `backend/app/main.py`
- `.env.example`
- `README.md`
- `PLAN.md`
- `BLUEPRINT.md`
- `LexLedgerAI.md`
- `docs/architecture.md`
- `docs/deployment-gcp.md`
- Add minimal backend smoke/test helper only if a natural existing location exists. Otherwise use inline TestClient and fake HTTP/probe verification.
- `subagents/` only if instructed by the Orchestrator; the Orchestrator normally owns session archives.

## Off-Limits

- Do not edit `reference-repo/`.
- Do not rewrite the retrieval service unless absolutely required.
- Do not add OpenAI/Voyage/Pinecone/Supabase or broad new cloud services.
- Do not make local hashing sound semantic.
- Do not make Qdrant or Ollama embeddings required for the app to start.

## Required Implementation

Add semantic embedding support using Ollama embeddings:

- `EMBEDDING_PROVIDER=ollama` should use Ollama's embeddings API.
- Add `EMBEDDING_MODEL`, defaulting to a real embedding model such as `nomic-embed-text`.
- Reuse `OLLAMA_BASE_URL` for the embedding endpoint unless a narrowly named override is truly needed.
- Prefer Ollama `POST /api/embed` with payload containing `model` and `input`.
- Parse responses defensively:
  - current API shape can return `embeddings` for one or more inputs
  - tolerate a single `embedding` response shape if easy, but do not overcomplicate
- Keep `EMBEDDING_PROVIDER=local_hashing` available for dependency-light demos and tests.
- Ensure the Qdrant collection vector size uses the configured embedding dimension.
- For Ollama semantic embeddings, the configured `EMBEDDING_DIM` must match the model's actual vector size or the collection check should fail clearly.
- Health/readiness/status should expose:
  - embedding provider
  - embedding model
  - embedding dimension
  - whether vector search is available
  - clear detail when Ollama embeddings are unavailable
- Retrieval and upload must degrade to SQLite FTS fallback if Ollama embeddings or Qdrant are unavailable.

## Documentation Requirements

Update docs to say:

- Semantic embeddings are implemented through Ollama embedding models.
- Recommended local setup:
  - `ollama pull nomic-embed-text`
  - `EMBEDDING_PROVIDER=ollama`
  - `EMBEDDING_MODEL=nomic-embed-text`
  - `EMBEDDING_DIM=768` unless the chosen model differs
- `local_hashing` is only fallback/demo mode and is not semantic.
- Cloud Run cannot reach a laptop `localhost` Ollama server; semantic embeddings on Cloud Run require a reachable Ollama endpoint or disabling Qdrant vectors.

## Verification Requirements

Run:

- `python -m compileall backend/app`
- TestClient smoke with `QDRANT_ENABLED=false` to ensure local hashing/Ollama config does not break SQLite fallback.
- A fake/stubbed Ollama embedding verification proving the adapter sends the expected payload and consumes returned semantic vectors.
- If Docker Qdrant is feasible, run a smoke where fake/stubbed or real embedding vectors create/search Qdrant points. If not feasible, explain why.
- `npm run build` for frontend if dependencies are installed.
- `docker build -t lexledgerai-backend:phase8 .` if feasible.

## Final Summary Format

```text
## Phase Summary: Phase 8 - Semantic Embeddings

### Built
- [What changed, with file paths]

### Verification
- [Commands run and results]

### Decisions
- [Implementation decisions made]

### Deviations
- [Any deviations from PLAN.md or BLUEPRINT.md]

### Open Questions
- [Anything unresolved]

### Changed Files
- [File path list]

### Status: COMPLETE | BLOCKED | PARTIAL
```
