Review `PLAN.md` and `BLUEPRINT.md` thoroughly for the LexLedgerAI project.

Context:
- LexLedgerAI is a self-hosted agentic RAG system for financial, legal, and regulatory document intelligence.
- Runtime stack: FastAPI, React, LangGraph, Qdrant, SQLite, n8n, Ollama, OpenRouter.
- Legacy cloud-era patterns may still exist in the repo, but the blueprint is authoritative.
- Do not preserve old assumptions just because they already exist in code.

Look for and fix all of the following:
1. Weak or regret-prone data models
2. Missing fields, indexes, lifecycle states, or schema constraints
3. Bad phase ordering or hidden dependencies
4. Missing scope boundaries and failure-mode handling
5. Underspecified interfaces, return shapes, or error contracts
6. Acceptance criteria that allow broken implementations to pass
7. Runtime/deployment constraints not captured in the plan
8. Missing infrastructure required by later phases
9. n8n workflow gaps for realistic local self-hosted operation
10. Ambiguity in the evidence-gap retrieval loop and verifier behavior

Instructions:
- Update `PLAN.md` directly with fixes.
- If `BLUEPRINT.md` is now behind the corrected plan, update it too so both stay aligned.
- Re-read the full plan after each round of edits and keep tightening until you find no more material issues.
- Keep the architecture local-first and portfolio-focused.

When finished, output:
1. A concise summary of all meaningful changes made
2. Any remaining risks or unresolved assumptions
3. `PLAN REVIEW COMPLETE`

