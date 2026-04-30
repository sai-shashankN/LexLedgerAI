# Phase 2 Repair - SQLite Connection Cleanup

## Goal

Repair the Phase 2 reviewer finding: SQLite connections in `backend/app/core/database.py` must be explicitly closed so health/readiness polling does not leak handles or lock the database on Windows.

## Reviewer Finding

`sqlite3.Connection` as a context manager commits or rolls back, but it does not close the connection. `initialize()` and `health_check()` currently use `with sqlite3.connect(...)` without an explicit close.

## Assigned Role

Repair Executor subagent.

## Write Scope

- `backend/app/core/database.py`
- optional targeted verification notes only if needed

## Off-Limits

- `reference-repo/**`
- unrelated backend files
- frontend files
- project docs other than this repair prompt

## Acceptance Criteria

- SQLite connections are explicitly closed in `initialize()` and `health_check()`.
- `python -m compileall backend/app` passes.
- A FastAPI/TestClient or direct store smoke check can create/use/delete a temporary SQLite database without `PermissionError`.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
