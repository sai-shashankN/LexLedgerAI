# LexLedgerAI Phase Prompt Archive

This folder contains the exact prompt files to dispatch against the repo with the orchestration pattern defined in [CLAUDE.md](C:\Users\LENOVO\Specializations\Agentic AI\LexLedgerAI\CLAUDE.md).

Source of truth:
- `C:\Users\LENOVO\Specializations\Agentic AI\LexLedgerAI\repo\BLUEPRINT.md`

Execution posture:
- Treat `BLUEPRINT.md` as authoritative.
- Ignore any partial or legacy progress that does not cleanly support the blueprint.
- Preserve existing code only when it materially accelerates the target architecture.

Recommended commands:

```bash
# Phase 0b plan review only
cat "Phase Prompts/Phase0b-recursive-review.md" | codex exec --full-auto -C "C:/Users/LENOVO/Specializations/Agentic AI/LexLedgerAI/repo" --skip-git-repo-check -m gpt-5.4 -

# Implementation phases use GPT-5.3-Codex (default)
cat "Phase Prompts/Phase1-Infrastructure-Reset.md" | codex exec --full-auto -C "C:/Users/LENOVO/Specializations/Agentic AI/LexLedgerAI/repo" --skip-git-repo-check -
```

| Phase | File | Model | Status |
|---|---|---|---|
| 0b | `Phase0b-recursive-review.md` | GPT-5.4 | ready |
| 1 | `Phase1-Infrastructure-Reset.md` | GPT-5.3-Codex | ready |
| 2 | `Phase2-Provider-Abstraction.md` | GPT-5.3-Codex | ready |
| 3 | `Phase3-Ingestion-Pipeline.md` | GPT-5.3-Codex | ready |
| 4 | `Phase4-Hybrid-Retrieval.md` | GPT-5.3-Codex | ready |
| 5 | `Phase5-Multi-Agent-Graph.md` | GPT-5.3-Codex | ready |
| 6 | `Phase6-Frontend-Rebrand.md` | GPT-5.3-Codex | ready |
| 7 | `Phase7-n8n-Workflows.md` | GPT-5.3-Codex | ready |
| 8 | `Phase8-Quality-and-Portfolio-Polish.md` | GPT-5.3-Codex | ready |

