You are GPT-5.3-Codex executing Phase 1 for LexLedgerAI.

Use `BLUEPRINT.md` as the source of truth, especially:
- `Current State`
- `Architecture Decisions`
- `Data Models`
- `Interface Contracts`
- `Phase 1 - Infrastructure Reset`

Working rules:
- Ignore existing progress if it conflicts with the blueprint.
- Keep useful code patterns only when they accelerate the target architecture.
- Do not preserve legacy Pinecone, MongoDB, Supabase, Redis, or OAuth paths just because they already exist.
- Make the repo converge toward the blueprint, not toward the current demo.

Phase goal:
- Remove cloud-only runtime dependencies.
- Stand up SQLite, Qdrant, FTS5 validation, job tracking, readiness/health endpoints, and demo sessions.

Implement the Phase 1 deliverables listed in `BLUEPRINT.md`, including:
- `app/core/config.py`
- `app/core/constants.py`
- `app/db/sqlite_client.py`
- `app/db/qdrant_client.py`
- `app/db/fts_client.py`
- `app/api/session.py`
- `app/api/jobs.py`
- `app/services/job_runner.py`
- `app/main.py`
- `requirements.txt`
- `docker-compose.yml`

Also remove or retire runtime references to:
- `app/db/pinecone_client.py`
- `app/db/mongodb.py`
- `app/db/supabase_client.py`
- `app/api/auth.py`
- `app/api/oauth.py`

Important constraints:
- Startup must fail fast for missing FTS5 or schema version mismatch.
- SQLite is the metadata source of truth.
- Qdrant stores embeddings only.
- API-created jobs must work even if n8n is absent.
- `GET /health` and `GET /ready` must match the blueprint contracts.

Before finishing:
- Self-review the implementation against the Phase 1 acceptance criteria in `BLUEPRINT.md`
- Run `python -m compileall app`
- Run `docker compose config`

Respond with:
## Phase Summary: Phase 1 - Infrastructure Reset

### Built
- ...

### Decisions
- ...

### Deviations
- ...

### Open Questions
- ...

### Status: COMPLETE | BLOCKED | PARTIAL

