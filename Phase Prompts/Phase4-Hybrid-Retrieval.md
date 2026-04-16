You are GPT-5.3-Codex executing Phase 4 for LexLedgerAI.

Use `BLUEPRINT.md` as the source of truth, especially:
- retrieval-related data models and contracts
- `Retrieval Result Type`
- `Phase 4 - Hybrid Retrieval`

Working rules:
- Assume the retrieval layer must become deterministic and debuggable.
- Ignore simplistic demo retrieval if it blocks the four-path design.
- Every retrieval path must resolve back to active chunks only unless explicitly configured otherwise.

Phase goal:
- Implement vector, keyword, entity, and temporal retrieval plus deterministic fusion and debug output.

Implement the Phase 4 deliverables listed in `BLUEPRINT.md`, including:
- `app/rag/retrieval/types.py`
- `app/rag/retrieval/vector.py`
- `app/rag/retrieval/keyword.py`
- `app/rag/retrieval/entity.py`
- `app/rag/retrieval/temporal.py`
- `app/rag/retrieval/fusion.py`
- `app/rag/retrieval/__init__.py`

Required semantics to honor:
- Filter support for `document_ids`, `source_type`, `date_from`, `date_to`, and `entity_types`
- Per-strategy score normalization before weighting
- Parent-child dedup that preserves parent metadata
- Debug output with counts, score ranges, duplicates dropped, filters applied, and timing

Before finishing:
- Self-review against the Phase 4 acceptance criteria in `BLUEPRINT.md`
- Run `python -m compileall app/rag/retrieval`

Respond with the standard phase summary format from `CLAUDE.md`.

