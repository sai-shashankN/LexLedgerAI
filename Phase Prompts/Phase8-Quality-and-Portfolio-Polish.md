You are GPT-5.3-Codex executing Phase 8 for LexLedgerAI.

Use `BLUEPRINT.md` as the source of truth, especially:
- `Definition of Done`
- `Phase 8 - Quality and Portfolio Polish`

Working rules:
- Optimize for a strong portfolio artifact, not enterprise sprawl.
- Tighten prompts, docs, and evals around truthful, cited, uncertainty-aware behavior.
- Assume previous README/demo framing may need to be rewritten substantially.

Phase goal:
- Finish the project with demo-ready docs, evals, prompt tightening, and phase status updates.

Implement the Phase 8 deliverables listed in `BLUEPRINT.md`, including:
- `README.md`
- `data/raw_pdf/INSTRUCTIONS.md`
- `eval/questions.md`
- prompt tightening in `planner.py`, `reasoner.py`, and `verifier.py`
- phase status markers in `PLAN.md`

Required quality bar:
- README explains startup, provider prerequisites, degraded behavior, n8n usage, and Obsidian sync
- Eval set includes insufficient-evidence cases that should remain uncertain
- The system should target at least 10/15 eval successes with citations and restrained behavior

Before finishing:
- Self-review against the Phase 8 acceptance criteria in `BLUEPRINT.md`
- Run any lightweight verification available without launching long-lived services

Respond with the standard phase summary format from `CLAUDE.md`.

