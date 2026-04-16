You are GPT-5.3-Codex executing Phase 5 for LexLedgerAI.

Use `BLUEPRINT.md` as the source of truth, especially:
- `Multi-Agent State`
- `Evidence-Gap Contract`
- `Phase 5 - Multi-Agent Graph`

Working rules:
- Replace the reference graph with the blueprint graph, not a light wrapper around the demo.
- Preserve explicit state transitions and iteration visibility.
- Do not allow the reasoner to cite evidence that was not retrieved.

Phase goal:
- Build the 4-agent reasoning core plus classifier, verifier, postprocess, and deterministic fallback branches.

Implement the Phase 5 deliverables listed in `BLUEPRINT.md`, including:
- `app/rag/agents/__init__.py`
- `app/rag/agents/classifier.py`
- `app/rag/agents/planner.py`
- `app/rag/agents/retriever.py`
- `app/rag/agents/reasoner.py`
- `app/rag/agents/verifier.py`
- `app/rag/agents/postprocess.py`
- `app/rag/graph.py`
- `app/rag/routes.py`

Required semantics to honor:
- Planner writes `sub_queries`, `retrieval_plan`, `retrieval_filters`, and `must_have_evidence`
- Retriever writes `retrieval_debug`, `evidence_gaps`, `evidence_gap_status`, and `attempted_gap_queries`
- Verifier checks unsupported claims, contradictions, missing citations, and overreach beyond evidence
- PostProcess persists both success and failure cases

Before finishing:
- Self-review against the Phase 5 acceptance criteria in `BLUEPRINT.md`
- Run `python -m compileall app/rag`

Respond with the standard phase summary format from `CLAUDE.md`.

