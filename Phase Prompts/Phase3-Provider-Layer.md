# Phase 3 - Provider Layer

## Goal

Add a narrow provider abstraction for LexLedgerAI generation providers so the backend can truthfully support Gemini, OpenRouter, and Ollama selection without hardcoding provider logic inside routes.

## Relevant Plan / Blueprint Sections

- `PLAN.md` Phase 3 - Provider Layer
- `BLUEPRINT.md` Phase 3 - Provider Layer
- Target resume claim: Gemini/OpenRouter/Ollama provider abstraction

## Assigned Role

Executor subagent.

## Write Scope

- `backend/app/core/settings.py`
- `backend/app/models/`
- `backend/app/services/`
- `backend/app/api/routes/`
- `backend/app/api/router.py` if needed
- `.env.example`
- `README.md` only if needed for minimal provider usage notes

## Off-Limits

- `reference-repo/**`
- frontend implementation
- retrieval, ingestion, agent workflow, or document parsing code
- unrelated docs rewrites
- adding heavyweight frameworks or cloud services

## Constraints and Project Patterns

- Follow `AGENTS.md`.
- Use GPT-5.5 only.
- Keep the implementation small, readable, and demoable.
- Missing optional provider credentials must degrade cleanly.
- Do not log prompt/document content or sensitive legal text.
- Prefer a clean factory/protocol/service abstraction over route-level provider branching.
- SDK dependencies are optional; if an SDK would bloat the phase, use standard-library HTTP or document that the provider is configured but not called.
- Generation support is enough for Phase 3. Embedding support may be documented as planned if not implemented.

## Acceptance Criteria

- Settings recognize:
  - `DEFAULT_PROVIDER`
  - `OPENROUTER_API_KEY`
  - `OPENROUTER_MODEL`
  - `OPENROUTER_BASE_URL`
  - `OLLAMA_BASE_URL`
  - `OLLAMA_MODEL`
  - `GEMINI_API_KEY`
  - `GEMINI_MODEL`
  - `GEMINI_EMBEDDING_MODEL` if relevant
- Provider factory/config recognizes provider aliases:
  - `openrouter`
  - `ollama`
  - `gemini`
  - `google`
- Health/readiness exposes provider status without crashing when credentials are missing.
- A small provider inspection endpoint exists, for example `GET /providers`.
- A minimal generation endpoint may exist, for example `POST /providers/generate`, if feasible without bloating the phase.
- Provider errors return structured API errors, not stack traces.
- `python -m compileall backend/app` passes.
- FastAPI TestClient smoke passes for health/readiness/providers with missing credentials.

## Verification Requirements

- Run `python -m compileall backend/app`.
- Run a backend import/startup or FastAPI TestClient smoke for:
  - `/health`
  - `/ready`
  - provider status endpoint
- If generation endpoint is added, test missing-credential behavior for Gemini/OpenRouter and disabled/unavailable behavior for Ollama without requiring real API keys.

## Final Summary Format

Use the `AGENTS.md` Executor Summary Format.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
