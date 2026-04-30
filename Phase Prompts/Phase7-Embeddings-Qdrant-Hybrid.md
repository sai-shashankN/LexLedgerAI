# Phase 7 - Embeddings and Qdrant Hybrid Retrieval

## Goal

Promote Qdrant from readiness boundary to a real vector retrieval layer. Generate embeddings for indexed chunks, store vectors in Qdrant with source payload, and combine Qdrant vector results with SQLite FTS/BM25 results. Preserve SQLite FTS fallback when Qdrant is disabled or unavailable.

## Relevant User Request

Minimum scope:

- Generate embeddings for chunks during upload/index.
- Store vectors in Qdrant with payload: `document_id`, `chunk_id`, `source_name`, `chunk_index`.
- Add retrieval mode that combines Qdrant vector results + SQLite FTS results.
- Keep FTS fallback when Qdrant is disabled/unavailable.
- Update README from optional Qdrant boundary to hybrid SQLite FTS + Qdrant vector retrieval.
- Add one smoke check proving upload creates searchable vector points and chat still cites retrieved chunks.

## Assigned Role

Executor subagent.

## Write Scope

- `backend/app/core/qdrant.py`
- `backend/app/core/settings.py`
- `backend/app/core/database.py`
- `backend/app/models/retrieval.py`
- `backend/app/services/`
- `backend/app/api/routes/retrieval.py` only if response model changes require it
- `.env.example`
- `README.md`
- `PLAN.md`
- `BLUEPRINT.md`
- `LexLedgerAI.md`
- `docs/architecture.md`
- `docs/deployment-gcp.md` if Qdrant deployment notes need updating

## Off-Limits

- `reference-repo/**`
- frontend implementation
- provider generation rewrites
- fake Qdrant success when disabled/unavailable
- heavyweight model downloads unless absolutely necessary

## Constraints and Project Patterns

- Follow `AGENTS.md`.
- Use GPT-5.5 only.
- Keep fallback clean: SQLite FTS must work without Qdrant.
- Do not log document text or query body content.
- Use a dependency-light embedding path. A deterministic local hashing embedder is acceptable for demoable vector retrieval if documented honestly.
- Keep model/API embeddings as a planned upgrade unless implemented.
- Prefer RRF fusion for combining vector and FTS ranked lists.
- Do not break existing chat citations; chat should still use source-backed chunks.

## Acceptance Criteria

- Settings include Qdrant collection and embedding settings, for example:
  - `QDRANT_COLLECTION`
  - `EMBEDDING_PROVIDER`
  - `EMBEDDING_DIM`
- Chunk embeddings are generated during upload/index.
- Qdrant collection is created when enabled/reachable.
- Qdrant points are upserted with payload containing at least:
  - `document_id`
  - `chunk_id`
  - `source_name`
  - `chunk_index`
- Retrieval attempts Qdrant vector search when Qdrant is enabled/reachable.
- Retrieval fuses Qdrant vector results and SQLite FTS results, returning source-backed chunks with retrieval source metadata.
- Retrieval falls back to SQLite FTS when Qdrant is disabled/unavailable.
- `/chat` continues to cite retrieved chunks.
- README and active docs truthfully say hybrid SQLite FTS + Qdrant vector retrieval is implemented when Qdrant is enabled, with local hashing embeddings unless a stronger embedding provider is implemented.
- `python -m compileall backend/app` passes.
- FastAPI TestClient smoke with Qdrant disabled still passes.
- If Docker/Qdrant is available, run a smoke with a Qdrant container proving upload creates searchable vector points and `/chat` cites retrieved chunks.

## Verification Requirements

- Run `python -m compileall backend/app`.
- Run FastAPI TestClient smoke with Qdrant disabled:
  - upload
  - retrieval
  - chat
- If possible, run Qdrant-backed smoke:
  - start or use Qdrant
  - set `QDRANT_ENABLED=true`, `QDRANT_URL`, collection name
  - upload sample doc
  - confirm Qdrant point count or vector search result
  - retrieve/chat with citations
- Check `reference-repo` remains clean.

## Final Summary Format

Use the `AGENTS.md` Executor Summary Format.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
