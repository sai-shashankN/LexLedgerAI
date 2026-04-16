You are GPT-5.3-Codex executing Phase 7 for LexLedgerAI.

Use `BLUEPRINT.md` as the source of truth, especially:
- job and API contracts
- `Phase 7 - n8n Workflows`

Working rules:
- Design for self-hosted local deployment, not SaaS assumptions.
- n8n wraps the runtime; it does not directly mutate SQLite or Qdrant.
- Triggers must be realistic with actual n8n node support.

Phase goal:
- Build n8n workflows for PDF ingest, Obsidian sync, and failed-job retry that match the real API contracts.

Implement the Phase 7 deliverables listed in `BLUEPRINT.md`, including:
- `n8n/workflows/pdf_ingest.json`
- `n8n/workflows/obsidian_sync.json`
- `n8n/workflows/retry_failed_jobs.json`
- `n8n/README.md`
- optional `n8n/workflows/health_watchdog.json`

Required workflow semantics:
- PDF ingest uses a realistic webhook or scheduled folder scan, not a fake always-on folder watcher
- Obsidian sync supports schedule plus optional manual webhook
- Retry flow polls retryable/failed jobs and respects `next_retry_at`
- README must document env vars, mounted folders, webhook URLs, and import steps

Before finishing:
- Self-review against the Phase 7 acceptance criteria in `BLUEPRINT.md`
- Validate that each workflow JSON parses cleanly

Respond with the standard phase summary format from `CLAUDE.md`.

