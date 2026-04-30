# Phase 6 - Deployment and Polish

## Goal

Add the narrow Cloud Run/Docker deployment layer and final documentation polish needed to truthfully support the project resume claim without adding fake enterprise architecture.

## Relevant Plan / Blueprint Sections

- `PLAN.md` Phase 6 - Deployment and Polish
- `BLUEPRINT.md` Phase 6 - Deployment and Polish
- Target resume claim:

```text
Built LexLedgerAI, a Cloud Run-deployable legal/regulatory RAG workspace with FastAPI, React, LangGraph-style agent orchestration, Qdrant/SQLite hybrid retrieval, Gemini/OpenRouter/Ollama provider abstraction, structured query logging, and citation-backed verifier workflows.
```

## Assigned Role

Executor subagent.

## Write Scope

- `Dockerfile`
- `README.md`
- `docs/`
- `.env.example`
- `backend/app/main.py` and `backend/app/core/settings.py` only if needed for Cloud Run/runtime metadata
- `frontend/src/App.tsx` and `frontend/src/styles.css` only for truthful status polish
- `frontend/package.json` only if required for build fixes

## Off-Limits

- `reference-repo/**`
- new Kubernetes, Terraform, BigQuery, Pub/Sub, Firestore, or Cloud SQL files
- broad backend feature rewrites
- new auth/multitenancy
- fake claims that embeddings/Qdrant semantic retrieval are complete

## Constraints and Project Patterns

- Follow `AGENTS.md`.
- Use GPT-5.5 only.
- Keep Cloud Run support narrow: one backend container, env vars, optional external Qdrant.
- Dockerfile should respect Cloud Run's injected `PORT` environment variable.
- README must clearly distinguish implemented now vs planned.
- Use official Cloud Run command shape: `gcloud run deploy SERVICE --image IMAGE_URL`.
- Include notes that local SQLite in Cloud Run container storage is ephemeral and demo-only; recommend external persistent metadata/vector services for non-demo use.
- Do not add CI/CD or GitHub Actions unless absolutely necessary.

## Acceptance Criteria

- Dockerfile can run locally and is Cloud Run-ready.
- Add `docs/deployment-gcp.md` or equivalent with:
  - Docker build command
  - local Docker run command
  - gcloud auth/project setup assumptions
  - container image tag/build/push path
  - `gcloud run deploy` command
  - required env vars
  - Qdrant local vs external/cloud notes
  - explicit no-Kubernetes/no-Terraform scope
- README includes:
  - what is currently implemented
  - what remains planned
  - local backend run
  - local frontend run
  - Docker run
  - Cloud Run deploy link/summary
  - provider matrix for local/OpenRouter/Ollama/Gemini
  - structured logging fields
  - truthful Qdrant/SQLite hybrid retrieval status
- `.env.example` is clean and current for active runtime.
- Frontend status copy is no longer stale Phase 1 text.
- `python -m compileall backend/app` passes.
- Backend TestClient smoke still passes for health/upload/chat.
- Frontend build runs if dependencies are installed or installable.
- Docker build is attempted if Docker is available; if not available, document the blocker.

## Verification Requirements

- Run `python -m compileall backend/app`.
- Run FastAPI TestClient smoke with temp SQLite/Qdrant disabled:
  - `/health`
  - `/ready`
  - `/documents/upload`
  - `/chat`
- Run frontend build if Node dependencies are available or can be installed.
- Run Docker build if Docker is available.
- Check `reference-repo` stayed clean.

## Final Summary Format

Use the `AGENTS.md` Executor Summary Format.

## Mutual-Review Rider

Your work will be reviewed by the Codex Orchestrator and may be cross-checked by GLM 5.1. Any silent regression, unverified claim, or mismatch between your summary and the actual diff can be flagged, so write as if both are already reading.
