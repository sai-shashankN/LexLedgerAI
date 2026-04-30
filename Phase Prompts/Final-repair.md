# Final Repair - Truthful Retrieval Claim

## Goal

Repair final acceptance findings by aligning project docs and blueprint language with the actual implemented retrieval layer.

## Reviewer Findings

1. The phrase `Qdrant/SQLite hybrid retrieval` overclaims the current implementation. The active retrieval path is SQLite FTS/BM25, while Qdrant is an optional readiness/integration boundary until embeddings are implemented.
2. `LexLedgerAI.md` still overclaims architecture/status and mentions endpoints/features not implemented, including `POST /chat/stream`.

## Assigned Role

Repair Executor subagent.

## Write Scope

- `PLAN.md`
- `BLUEPRINT.md`
- `LexLedgerAI.md`
- `README.md`
- `docs/architecture.md`
- `docs/deployment-gcp.md` only if needed for wording consistency

## Off-Limits

- `reference-repo/**`
- backend implementation files
- frontend implementation files
- adding fake embeddings or fake Qdrant vector retrieval

## Acceptance Criteria

- Replace overstrong current-state claims of `Qdrant/SQLite hybrid retrieval` with truthful language such as `SQLite FTS/BM25 retrieval with an optional Qdrant integration boundary`.
- Keep Qdrant vector retrieval clearly marked as planned until real embeddings and vector search are implemented.
- Update the target resume claim to be truthful.
- `LexLedgerAI.md` clearly distinguishes implemented vs planned.
- Remove or mark unimplemented endpoints/features as planned, including `POST /chat/stream`.
- Do not weaken implemented claims that are actually true: FastAPI, React status frontend, provider abstraction, structured logging, Cloud Run deployability, citation-backed verifier workflow.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
