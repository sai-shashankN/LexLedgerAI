# Phase 7 Repair Prompt - Optional Qdrant Readiness Semantics

## Goal

Repair the Phase 7 readiness behavior so optional Qdrant unavailability does not fail overall service readiness when SQLite fallback retrieval is still available.

Mutual-review rider: Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.

## Assigned Role

Repair Executor.

## Write Scope

- `backend/app/api/routes/system.py`
- Add/update a minimal backend test or smoke script only if an existing suitable test location exists. If no test harness exists, run a TestClient smoke command and report it instead.

## Off-Limits

- Do not edit `reference-repo/`.
- Do not refactor unrelated system route logic.
- Do not change Qdrant retrieval behavior, document ingestion, or provider behavior.

## Finding To Repair

Reviewer finding:

`backend/app/api/routes/system.py`: `/ready` currently marks the service not ready when optional Qdrant is enabled but unavailable, even though upload and retrieval continue to work through SQLite FTS fallback. This conflicts with the optional/fallback behavior expected for Phase 7.

## Required Behavior

- `/health` still returns 200 and reports Qdrant truthfully.
- `/ready` should remain ready when:
  - SQLite is ok.
  - Providers are ok/degraded/disabled.
  - Qdrant is disabled, ok, or unavailable/error as an optional dependency.
- `/ready` response must still expose `components.qdrant.status="unavailable"` and `vector_search_available=false` when Qdrant cannot be reached.
- A truly broken required dependency like SQLite should still make `/ready` return 503.

## Verification Requirements

Run:

- `python -m compileall backend/app`
- A TestClient smoke where `QDRANT_ENABLED=true` and `QDRANT_URL` points to an unreachable local port:
  - upload succeeds with SQLite fallback
  - retrieval succeeds with SQLite fallback
  - `/ready` returns 200
  - `/ready` body shows Qdrant unavailable and vector search unavailable

## Final Summary Format

```text
## Phase Summary: Phase 7 Repair - Optional Qdrant Readiness

### Built
- [What changed, with file paths]

### Verification
- [Commands run and results]

### Decisions
- [Implementation decisions made]

### Deviations
- [Any deviations from the repair prompt]

### Open Questions
- [Anything unresolved]

### Changed Files
- [File path list]

### Status: COMPLETE | BLOCKED | PARTIAL
```
