You are GPT-5.3-Codex executing Phase 3 for LexLedgerAI.

Use `BLUEPRINT.md` as the source of truth, especially:
- `Architecture Decisions`
- ingestion-related data models
- ingestion and retrieval interface contracts
- `Phase 3 - Ingestion Pipeline`

Working rules:
- Treat the current demo ingest path as disposable unless it cleanly matches the blueprint.
- Preserve deterministic behavior and recoverable failure states.
- Build for re-index safety, archival semantics, and future entity/event retrieval.

Phase goal:
- Implement upload and Obsidian sync flows that parse, chunk, embed, and persist to SQLite, Qdrant, and FTS with safe revision promotion.

Implement the Phase 3 deliverables listed in `BLUEPRINT.md`, including:
- `app/rag/types.py`
- `app/rag/parser.py`
- `app/rag/chunker.py`
- `app/rag/embedder.py`
- `app/rag/entities.py`
- `app/rag/indexer.py`
- `app/rag/sync.py`
- `app/api/upload.py`
- `app/rag/routes.py`

Required semantics to honor:
- Dedup by `(source_type, source_uri)` for identity and `(hash, parse_version)` for content identity
- Re-index is append-and-swap, never in-place mutation
- Prior active revisions remain queryable on Qdrant failure
- Missing Obsidian files are archived by default
- Entity/event extraction may be stubbed, but its output shape must already be stable

Before finishing:
- Self-review against the Phase 3 acceptance criteria in `BLUEPRINT.md`
- Run `python -m compileall app/rag`

Respond with the standard phase summary format from `CLAUDE.md`.

