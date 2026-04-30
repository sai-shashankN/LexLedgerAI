# Phase 5 Repair - Citation Marker Validation

## Goal

Repair the Phase 5 verifier false positive where provider-generated answers can cite invalid marker IDs such as `[99]` while the verifier still reports support.

## Reviewer Finding

`backend/app/services/agentic_chat.py` checks that citation markers exist, but it does not parse answer marker IDs and compare them to returned citation IDs. A provider answer citing `[99]` while only citation `[1]` exists incorrectly passes verification.

## Assigned Role

Repair Executor subagent.

## Write Scope

- `backend/app/services/agentic_chat.py`
- optional `backend/app/models/chat.py` only if a small verifier metadata field is required
- optional targeted verification notes only in final summary

## Off-Limits

- `reference-repo/**`
- unrelated backend files
- frontend files
- provider rewrites
- retrieval/schema rewrites
- docs rewrites

## Acceptance Criteria

- Parse bracket citation markers from the final answer.
- Validate every marker ID against returned `state.citations[*].citation_id`.
- Verifier support is false when markers are missing, invalid, or not tied to retrieved chunks.
- `cited_chunk_ids` contains chunks for actually cited valid markers, not every returned citation.
- Add verifier warning for invalid citation markers.
- Existing extractive fallback answers still pass verification when they cite valid markers.
- `python -m compileall backend/app` passes.
- A targeted smoke or unit-style probe verifies provider output containing `[99]` fails verifier support when only `[1]` exists.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
