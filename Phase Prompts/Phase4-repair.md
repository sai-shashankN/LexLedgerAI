# Phase 4 Repair - Obsidian Sync Safety

## Goal

Repair the Phase 4 reviewer findings in Obsidian markdown sync without broad refactors.

## Reviewer Findings

1. Obsidian sync can escape the requested vault through symlinked markdown files.
2. Obsidian sync aborts the whole sync when one markdown note is empty or non-indexable.

## Assigned Role

Repair Executor subagent.

## Write Scope

- `backend/app/services/documents.py`
- optional targeted verification notes only if needed

## Off-Limits

- `reference-repo/**`
- unrelated backend files
- frontend files
- broad retrieval/schema changes
- docs rewrites

## Acceptance Criteria

- Resolve and validate each markdown candidate before indexing.
- Skip symlinked markdown files, or require resolved paths to remain under the resolved vault root.
- Empty or non-indexable markdown notes increment `skipped_files` and do not abort the whole sync.
- Valid markdown notes in the vault still index successfully.
- `python -m compileall backend/app` passes.
- FastAPI TestClient smoke passes for:
  - normal upload/list/search
  - normal Obsidian sync
  - symlink escape case
  - empty-note case

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
