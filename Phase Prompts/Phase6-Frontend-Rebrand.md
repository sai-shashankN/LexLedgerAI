You are GPT-5.3-Codex executing Phase 6 for LexLedgerAI.

Use `BLUEPRINT.md` as the source of truth, especially:
- `Phase 6 - Frontend Rebrand`
- frontend-related API expectations from prior phases

Working rules:
- Rebrand aggressively toward LexLedgerAI.
- Remove Google OAuth assumptions entirely.
- Surface the retrieval and verifier metadata that make the system demoable.

Phase goal:
- Convert the frontend from the legacy auth-centric shell into a LexLedgerAI document intelligence UI.

Implement the Phase 6 deliverables listed in `BLUEPRINT.md`, including:
- brand replacement to `LexLedgerAI`
- `frontend/src/context/AuthContext.jsx`
- `frontend/src/api/client.js`
- `frontend/src/pages/Dashboard.jsx`
- `frontend/src/pages/Landing.jsx`
- removal of OAuth-only pages/components not needed in v1

Required UI behavior:
- Show citations, confidence, contradictions, provider/model, degraded mode notices, and fallback notices
- Upload flow must expose job status instead of pretending indexing is instant
- Dashboard or documents view must list indexed and failed documents

Before finishing:
- Self-review against the Phase 6 acceptance criteria in `BLUEPRINT.md`
- Run `npm run build` in `frontend`

Respond with the standard phase summary format from `CLAUDE.md`.

