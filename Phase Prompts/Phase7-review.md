# Phase 7 Review Prompt - Embeddings and Qdrant Hybrid Retrieval

## Goal

Review the Phase 7 implementation for embeddings, Qdrant vector indexing, hybrid retrieval, fallback behavior, and documentation truthfulness.

Mutual-review rider: Your review or test report will be audited by the Codex Orchestrator and may be cross-checked by GLM 5.1. Unsupported recommendations, missed file evidence, vague risk claims, or unreproducible test claims can be challenged, so write as if both are already reading.

## Assigned Role

Reviewer subagent.

## Read Scope

- `AGENTS.md`
- `PLAN.md`
- `BLUEPRINT.md`
- `README.md`
- `.env.example`
- `backend/app/core/qdrant.py`
- `backend/app/core/settings.py`
- `backend/app/core/database.py`
- `backend/app/services/documents.py`
- `backend/app/models/retrieval.py`
- `backend/app/models/health.py`
- `backend/app/api/routes/documents.py`
- `backend/app/api/routes/retrieval.py`
- `backend/app/api/routes/chat.py`
- `backend/app/main.py`
- `docs/deployment-gcp.md`
- `docs/architecture.md`

## Off-Limits

- Do not edit files.
- Do not edit, refactor, or prepare anything inside `reference-repo/`.

## Review Checklist

- Upload/index generates embeddings for chunks when Qdrant is enabled and reachable.
- Qdrant points include payload fields `document_id`, `chunk_id`, `source_name`, and `chunk_index`.
- Retrieval fuses Qdrant vector results with SQLite FTS results and preserves source-backed chunk citations.
- SQLite FTS fallback still works when Qdrant is disabled or unavailable.
- `/health` and `/ready` degrade cleanly and expose useful Qdrant status without crashing.
- README/docs describe the implemented hybrid SQLite FTS + Qdrant vector retrieval without overclaiming semantic embedding quality.
- `.env.example` includes the active Qdrant and embedding settings.
- No active code or docs were written inside `reference-repo/`.

## Verification Context From Orchestrator

The Orchestrator ran:

- `python -m compileall backend/app`: PASS.
- FastAPI TestClient with `QDRANT_ENABLED=false`: PASS for upload and SQLite FTS fallback retrieval.
- Docker Qdrant smoke with local container: PASS. Upload created one Qdrant point, hybrid retrieval returned `vector_score`, and `/chat` cited the retrieved chunk with verifier support.

Do not simply trust these claims; inspect whether the implementation supports them and call out any residual risks.

## Required Output Format

```text
## Review: Phase 7 - Embeddings and Qdrant Hybrid Retrieval

### Verdict: ACCEPT | NEEDS_REPAIR | BLOCKED

### Verification
- [Commands or inspections performed]

### Findings
- [Findings with file paths and line numbers]

### Repair Brief
- [Only if NEEDS_REPAIR]

### Residual Risk
- [Remaining uncertainty]
```
