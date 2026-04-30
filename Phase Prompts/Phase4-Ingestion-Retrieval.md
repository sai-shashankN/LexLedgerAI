# Phase 4 - Ingestion and Retrieval

## Goal

Add a narrow, demoable ingestion and retrieval layer for LexLedgerAI: documents can be indexed, chunked, stored in SQLite, searched through SQLite FTS/BM25-style keyword retrieval, and optionally prepared for Qdrant vector retrieval when Qdrant is configured.

## Relevant Plan / Blueprint Sections

- `PLAN.md` Phase 4 - Ingestion and Retrieval
- `BLUEPRINT.md` Phase 4 - Ingestion and Retrieval
- Target resume claim: Qdrant/SQLite hybrid retrieval

## Assigned Role

Executor subagent.

## Write Scope

- `backend/app/core/database.py`
- `backend/app/core/settings.py`
- `backend/app/core/qdrant.py`
- `backend/app/models/`
- `backend/app/services/`
- `backend/app/api/routes/`
- `backend/app/api/router.py` if needed
- `backend/requirements.txt` if a small required dependency is justified
- `.env.example`
- `README.md` only for minimal truthful usage/status notes

## Off-Limits

- `reference-repo/**`
- frontend implementation
- Phase 5 agent orchestration/chat verifier flow
- Cloud Run/deployment docs polish
- broad rewrites of existing provider code unless required for a narrow ingestion/retrieval interface

## Constraints and Project Patterns

- Follow `AGENTS.md`.
- Use GPT-5.5 only.
- Keep the implementation small, readable, and demoable.
- Do not log document contents or sensitive legal text.
- Prefer SQLite FTS5 for local keyword retrieval.
- Use Reciprocal Rank Fusion only if there are two real ranked lists. Do not fake vector quality.
- If Qdrant vector indexing/search cannot be fully implemented without adding embeddings, add a clean optional adapter and make limitations explicit in API/docs.
- PDF support may use a small dependency such as `pypdf`; if not added, PDF extraction must be honestly rejected or marked unsupported.
- Obsidian sync should be a local markdown-folder sync hook, not an Obsidian plugin or cloud workflow.

## Acceptance Criteria

- SQLite schema supports:
  - `documents`
  - `chunks`
  - FTS index/table for chunk text
- `POST /documents/upload` can index at least `.txt`, `.md`, and preferably `.pdf` if a lightweight dependency is added.
- `POST /index/obsidian-sync` can index markdown files from a configured local vault/folder path.
- `GET /documents` lists indexed documents with source metadata.
- A retrieval endpoint exists, for example `POST /retrieval/search`, returning source-backed chunks with document id, chunk id, score, source path/name, and text preview.
- Retrieval works locally with SQLite even when Qdrant is disabled.
- Qdrant behavior is optional and graceful when disabled/unavailable.
- Health/readiness still pass.
- No full document text is emitted in logs.
- `python -m compileall backend/app` passes.
- FastAPI TestClient smoke can:
  - upload/index sample markdown or text
  - list documents
  - search for a term and receive a cited/source-backed chunk
  - run Obsidian sync against a temporary markdown folder

## Verification Requirements

- Run `python -m compileall backend/app`.
- Run a FastAPI TestClient smoke with a temporary SQLite path and Qdrant disabled:
  - `/health`
  - `/ready`
  - `/documents/upload`
  - `/documents`
  - retrieval search endpoint
  - `/index/obsidian-sync`
- If PDF support is added, verify at least import/compile and document limitations if no sample PDF is available.

## Final Summary Format

Use the `AGENTS.md` Executor Summary Format.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
