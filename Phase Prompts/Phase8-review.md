# Phase 8 Review Prompt - Semantic Embeddings

## Goal

Review the Phase 8 implementation for true semantic Ollama embeddings, Qdrant integration safety, fallback behavior, and documentation truthfulness.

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
- `backend/app/models/health.py`
- `backend/app/main.py`
- `backend/app/services/documents.py`
- `backend/app/api/routes/system.py`
- `docs/architecture.md`
- `docs/deployment-gcp.md`

## Off-Limits

- Do not edit files.
- Do not edit or touch `reference-repo/`.

## Review Checklist

- `EMBEDDING_PROVIDER=ollama` is a real semantic embedding path, not another hashing alias.
- Ollama embedding calls use the intended API shape defensively.
- `EMBEDDING_MODEL` is configurable and documented, with `nomic-embed-text` or equivalent as the recommended local model.
- `EMBEDDING_DIM` is handled honestly: collection creation uses it, mismatches fail clearly, and docs explain it must match the selected model.
- Qdrant search/upsert degrades to SQLite FTS fallback if Ollama embeddings or Qdrant are unavailable.
- `/health` and `/ready` expose provider/model/dimension/vector availability without making optional embeddings a startup blocker.
- `local_hashing` remains available but is not described as semantic.
- README/PLAN/BLUEPRINT/resume claim no longer imply only local hashing if semantic Ollama embeddings are implemented.
- No files under `reference-repo/` were changed.

## Suggested Verification

Run or inspect equivalent:

- `python -m compileall backend/app`
- TestClient with `QDRANT_ENABLED=false`
- TestClient or direct adapter smoke with unreachable Ollama embeddings
- Fake/stubbed Ollama embedding response proving vector parsing and fallback behavior
- Frontend build if dependencies are installed

## Required Output Format

```text
## Review: Phase 8 - Semantic Embeddings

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
