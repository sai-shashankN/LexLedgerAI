# Phase 5 - Agentic Workspace

## Goal

Add a narrow LangGraph-style agentic RAG workflow in code: planner, retriever, reasoner, and verifier nodes that answer user questions with source-backed citations, confidence metadata, and retrieval trace output.

## Relevant Plan / Blueprint Sections

- `PLAN.md` Phase 5 - Agentic Workspace
- `BLUEPRINT.md` Phase 5 - Agentic Workspace
- Target resume claim: LangGraph-style agent orchestration and citation-backed verifier workflows

## Assigned Role

Executor subagent.

## Write Scope

- `backend/app/core/database.py` only if conversation persistence is added
- `backend/app/models/`
- `backend/app/services/`
- `backend/app/api/routes/`
- `backend/app/api/router.py` if needed
- `backend/app/main.py` only for root metadata
- `.env.example` only if a small runtime flag is needed
- `README.md` only for minimal truthful Phase 5 usage/status notes

## Off-Limits

- `reference-repo/**`
- frontend implementation
- Cloud Run/deployment docs polish
- broad provider rewrites
- fake vector retrieval or fake model confidence
- adding LangGraph as a dependency unless there is a strong reason; a LangGraph-style graph in code is enough for this phase

## Constraints and Project Patterns

- Follow `AGENTS.md`.
- Use GPT-5.5 only.
- Do not log document contents, prompts, or generated legal text.
- Use the existing `RetrievalService` for evidence.
- Use the existing `ProviderFactory` for optional generation.
- Missing provider credentials must degrade cleanly.
- If provider generation is unavailable, return a conservative extractive answer from retrieved chunks rather than pretending model synthesis happened.
- Verifier should check answer/citation support using available retrieved chunks and expose structured metadata.
- Confidence must be an explicit heuristic tied to retrieval/citation/verifier status, not fake certainty.

## Acceptance Criteria

- `POST /chat` exists.
- Request supports at least:
  - `query`
  - optional `provider`
  - optional `model`
  - `limit`
  - `include_trace`
- Response includes:
  - `answer`
  - `citations`
  - `confidence`
  - `provider`
  - `model`
  - `workflow_trace`
  - `verifier`
  - `retrieval_count`
- Workflow trace names the nodes:
  - planner
  - retriever
  - reasoner
  - verifier
- Answers include citation references to source-backed chunks.
- Verifier reports whether citations are present, whether the answer is supported by retrieved evidence, and any warnings.
- Structured logging captures provider/model/query_length/retrieval_count/citation_count/confidence for chat requests without logging prompt or document content.
- Health/readiness still pass.
- `python -m compileall backend/app` passes.
- FastAPI TestClient smoke can:
  - index a sample markdown/text document
  - call `/chat`
  - receive an answer with at least one citation and verifier metadata
  - verify missing provider credentials do not crash the chat path

## Verification Requirements

- Run `python -m compileall backend/app`.
- Run a FastAPI TestClient smoke with a temporary SQLite path and Qdrant disabled:
  - `/health`
  - `/ready`
  - `/documents/upload`
  - `/chat`
  - optional provider request with missing credentials, proving graceful fallback/error handling

## Final Summary Format

Use the `AGENTS.md` Executor Summary Format.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
