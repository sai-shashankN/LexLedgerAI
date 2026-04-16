You are GPT-5.3-Codex executing Phase 2 for LexLedgerAI.

Use `BLUEPRINT.md` as the source of truth, especially:
- `Architecture Decisions`
- `Interface Contracts`
- `provider_runtime` data model
- `Phase 2 - Provider Abstraction`

Working rules:
- Assume Phase 1 is the baseline even if current repo state is messy.
- Ignore partial provider logic that does not match the blueprint.
- Optimize for explicit typed contracts and clean failure handling.

Phase goal:
- Create a unified OpenRouter + Ollama provider layer behind a single protocol for chat, stream, embeddings, and health checks.

Implement the Phase 2 deliverables listed in `BLUEPRINT.md`, including:
- `app/providers/__init__.py`
- `app/providers/base.py`
- `app/providers/errors.py`
- `app/providers/openrouter.py`
- `app/providers/ollama.py`
- `app/providers/factory.py`
- `app/providers/registry.py`

Important constraints:
- The same provider does not have to serve chat and embeddings.
- Health checks must return structured degraded/unreachable results instead of crashing.
- Embedding dimensions must be surfaced before Qdrant writes.
- Errors must stay typed through API-facing boundaries.

Before finishing:
- Self-review against the Phase 2 acceptance criteria in `BLUEPRINT.md`
- Run `python -m compileall app/providers`

Respond with the standard phase summary format from `CLAUDE.md`.

