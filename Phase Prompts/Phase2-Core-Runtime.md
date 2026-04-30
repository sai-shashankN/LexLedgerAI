# Phase 2 - Core Runtime

## Goal

Implement the narrow active runtime foundation for LexLedgerAI:

- FastAPI app structure
- SQLite metadata path
- optional Qdrant integration
- structured JSON-style logging
- `/health` and `/ready`

This phase should build the actual active backend runtime, not the full product.

## Relevant Plan Sections

- `PLAN.md`:
  - Ordered Phases -> Phase 2 - Core Runtime
  - Acceptance Criteria
- `BLUEPRINT.md`:
  - Phase 2 - Core Runtime
  - Logging Contract
  - Deployment Layer Notes

## Assigned Role

Executor subagent.

## Write Scope

- `backend/**`
- top-level docs only if required for this runtime phase

## Off-Limits

- `reference-repo/**`
- frontend implementation except for unavoidable runtime contract notes
- full provider integrations beyond what is required to support health/readiness plumbing

## Constraints

- Keep runtime narrow and defensible.
- Use SQLite for the active metadata path.
- Qdrant should be optional and degrade cleanly when not configured.
- Logging must be structured and must not dump sensitive document text.
- `/health` and `/ready` must return structured component status.
- Do not overbuild cloud infrastructure in this phase.

## Acceptance Criteria

- Backend app starts cleanly.
- SQLite path is created/initialized.
- Qdrant status is reported safely when configured or absent.
- Structured logs include:
  - request_id
  - event or route
  - provider
  - model
  - query_length
  - retrieval_count
  - citation_count
  - confidence
  - latency_ms
  - status or error
- `/health` and `/ready` exist and are stable.

## Verification Requirements

- Run `python -m compileall backend/app`
- Run a backend import/startup check if feasible

## Final Summary Format

Use the standard executor summary format from `AGENTS.md`.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
