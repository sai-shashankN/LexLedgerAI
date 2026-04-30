# Phase 1 - Project Scaffold

## Goal

Create the real LexLedgerAI project structure in the top-level workspace outside `reference-repo/`, establishing the active backend, frontend, docs, environment, and deployment files that future phases will build on.

## Relevant Plan Sections

- `PLAN.md`:
  - Objective
  - Scope
  - Ordered Phases -> Phase 1 - Project Scaffold
- `BLUEPRINT.md`:
  - Phase 1 - Project Scaffold

## Assigned Role

Executor subagent.

## Write Scope

- Top-level workspace only:
  - `backend/`
  - `frontend/`
  - `docs/`
  - `README.md`
  - `.env.example`
  - `Dockerfile`
  - supporting top-level project files needed for scaffold

## Off-Limits

- `reference-repo/` is read-only.
- Do not edit legacy reference code.
- Do not implement full ingestion, provider integrations, or multi-agent logic yet unless necessary for a minimal scaffold.

## Constraints

- Scaffold the real project, do not reuse the reference repo as the runtime.
- Keep the structure minimal and clean.
- The scaffold must reflect the intended stack:
  - FastAPI backend
  - React frontend
  - Qdrant + SQLite hybrid retrieval
  - OpenRouter / Ollama / Gemini provider abstraction
  - LangGraph-style agent orchestration
  - Cloud Run deployment path
- Claims in docs must clearly distinguish `implemented now` vs `planned`.

## Acceptance Criteria

- Real top-level code directories exist outside `reference-repo/`.
- The repo has a clean project README for the actual LexLedgerAI app.
- `.env.example` exists for the active runtime path.
- `Dockerfile` exists for the active runtime path.
- The scaffold is ready for Phase 2 runtime implementation.

## Verification Requirements

- List created files and directories.
- Confirm `reference-repo/` was not modified.

## Final Summary Format

Use the standard executor summary format from `AGENTS.md`.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
