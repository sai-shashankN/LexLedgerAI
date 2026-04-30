# LexLedgerAI

## Project Summary

LexLedgerAI is a self-hosted, agentic RAG project for financial, legal, and regulatory document intelligence.
It is positioned as a fintech and regtech-flavored portfolio project, not a production system.

## Goals

- Build a strong portfolio project for fintech applications.
- Answer questions over financial, policy, compliance, and ledger-adjacent documents.
- Support both raw PDFs and curated markdown knowledge.
- Keep the runtime agentic flow in code and move operational workflows into automation.
- Make the system easy to demo locally with self-hosted model support.

## Non-Goals

- Production-grade security, uptime, or enterprise hardening.
- Real money movement, payments, underwriting, or customer financial operations.
- Complex multi-tenant infrastructure.
- Heavy MLOps or large-scale data engineering.

## Constraints

- Self-hosted friendly.
- Cool, impressive, and demoable matters more than enterprise completeness.
- OpenRouter stays for flexibility.
- Ollama is included as a local model backend.
- Gemini / Google AI support is included for cloud-friendly demos and GCP-adjacent positioning.
- n8n is planned around the core system, not as a replacement for the runtime reasoning graph.
- Obsidian is used as a curated knowledge source, not as the retrieval engine.
- Add a Cloud Run deployment path without dragging the project into full enterprise-cloud complexity.

## Architecture Overview

- Frontend: React + Vite status frontend now; fuller chat and document workspace is planned.
- Backend API: FastAPI.
- Runtime orchestration: LangGraph-style query-time planning, retrieval, reasoning, verification, and answer checks.
- Workflow automation: n8n is planned for ingestion, sync, scheduled jobs, retries, and review flows.
- Model providers: OpenRouter, Ollama, and Gemini / Google AI behind a shared provider abstraction.
- Parsing: pypdf-based local PDF extraction now; higher-quality complex PDF parsing is planned.
- Knowledge sources:
  - Raw PDFs for source-of-truth documents.
  - Obsidian vault for curated summaries, notes, and policy explainers.
- Implemented retrieval:
  - SQLite FTS/BM25-backed keyword retrieval for indexed chunks, exact terms, clauses, and citation-backed answers.
  - Optional Qdrant vector retrieval with Ollama semantic embeddings or deterministic local hashing fallback vectors and RRF fusion with SQLite FTS.
- Planned retrieval:
  - Entity and temporal indices for structured lookup over extracted events and references.
  - Hybrid retrieval, reranking, confidence-weighted fusion, and iterative retrieval loops.
- Reasoning agents:
  - Planner agent for query decomposition.
  - Retrieval agent for source and index selection.
  - Reasoning agent for synthesis and answer construction.
  - Verifier agent for contradiction checks, confidence calibration, and chunk-level citations.
- Metadata store: SQLite for local-first simplicity in v1, with room to move entity and event data to Postgres later.
- Deployment path:
  - Local-first Docker setup for development.
  - Cloud Run-ready backend deployment for resume credibility and easy GCP demos.
- Observability: structured logs now; Langfuse-style traces, prompts, and model comparisons are planned.
- Logging:
  - Structured JSON logs for request, retrieval, provider, verifier, and latency events.
- Health:
  - `/health` for liveness and provider status snapshots.
  - `/ready` for readiness against core demo dependencies.

## High-Level Data Model

- documents
  - id, source_type, title, path, hash, status, created_at
- chunks
  - id, document_id, text, metadata, embedding_id
- notes
  - id, obsidian_path, title, tags, linked_sources
- entities
  - id, canonical_name, aliases, entity_type, source_refs
- events
  - id, entity_ids, event_type, event_time, temporal_precision, source_refs
- relations
  - id, subject_entity_id, predicate, object_entity_id, confidence, source_refs
- conversations
  - id, session_id, user_query, answer, sources, provider, model, created_at
- jobs
  - id, workflow_type, status, started_at, finished_at, error

## API Surface

Implemented now:

- `POST /chat`
  - Ask a question and return answer plus cited sources.
- `POST /documents/upload`
  - Upload raw PDF documents for parsing and indexing.
- `POST /index/obsidian-sync`
  - Trigger or enqueue Obsidian vault indexing.
- `GET /documents`
  - List indexed documents and statuses.
- `POST /retrieval/search`
  - Search indexed chunks through SQLite FTS/BM25 retrieval.
- `GET /health`
  - Local health/debug endpoint.
- `GET /ready`
  - Readiness endpoint for local Docker and Cloud Run startup checks.

Planned:

- `POST /chat/stream`
  - Stream the answer for the UI after the chat workspace grows beyond the status frontend.

## Auth Model

- v1: no real auth required for local demo mode.
- Optional later: simple login or demo-session token.
- Do not build enterprise auth unless the project scope changes.

## Technology Choices

- React + Vite: simple frontend stack, fast iteration.
- FastAPI: clean Python API layer for RAG and parsing.
- LangGraph-style orchestration: runtime agentic flow and branching logic without claiming the LangGraph package is required in the current implementation.
- n8n: planned surrounding automation and orchestration layer.
- OpenRouter: fast provider flexibility for experiments.
- Ollama: self-hosted local models for demos and cost control.
- Gemini / Google AI: GCP-aligned provider path for hosted demos and Capgemini-style cloud positioning.
- Qdrant: optional vector store now when enabled and reachable, using Ollama semantic embeddings when configured or local hashing fallback vectors for demos.
- SQLite: lowest-friction metadata store for a portfolio build.
- Langfuse: planned observability option if trace and prompt comparison requirements grow.
- Obsidian: curated knowledge layer that improves retrieval quality and narrative answers.
- Cloud Run: simple deploy target for backend-only cloud demos without adopting Kubernetes or Terraform.

## Capgemini-Ready Layer

- Add Gemini provider support for chat generation through the same provider abstraction used by OpenRouter and Ollama.
- Keep embeddings provider-independent; Ollama embeddings are implemented, while Gemini embeddings are not implemented in v1 and should be documented honestly.
- Make the backend Cloud Run-deployable with a single-container path and explicit environment-variable configuration.
- Add structured request and RAG event logging with:
  - request_id
  - route or event name
  - provider
  - model
  - query_length
  - retrieval_count
  - citation_count
  - confidence
  - latency_ms
  - status or error
- Ensure health and readiness endpoints degrade cleanly when optional providers are missing.
- Clean `.env.example` so only active runtime variables are foregrounded and legacy reference-stack variables are marked legacy.
- Keep the implementation narrow enough that every cloud or logging claim is actually defensible.

## Advanced AI Upgrades

- Multi-index retrieval across vector, keyword, entity, temporal, and relation-aware stores after embeddings and structured extraction are implemented.
- Iterative retrieval loops where the system identifies evidence gaps and fetches additional context.
- Confidence-weighted fusion instead of naive top-k concatenation.
- Explicit contradiction handling across sources before final answer generation.
- Chunk-level citations with answer-level confidence scoring.
- Temporal event extraction for timeline and recurrence queries.
- Entity linking and relation extraction for graph-style reasoning over documents.
- Pattern-detection workflows for recurring cycles, co-occurrence, and anomaly-style queries.
- Multi-agent separation so planning, retrieval, reasoning, and verification are distinct and debuggable.

## Milestones

### Phase 1 - Core Foundation

- Settle project structure and naming around LexLedgerAI.
- Stand up FastAPI, React, LangGraph-style orchestration, SQLite retrieval, and optional Qdrant readiness locally.
- Add provider abstraction for OpenRouter, Ollama, and Gemini.
- Add health/readiness endpoints and structured logging primitives.

### Phase 2 - Ingestion and Indexing

- Implement PDF upload, parsing, chunking, and indexing.
- Add Obsidian vault sync flow.
- Add n8n workflows for scheduled ingestion and retry handling when automation scope is implemented.

### Phase 3 - Agentic RAG

- Build query classification, retrieval, generation, and grounding loop.
- Return source citations and provider/model metadata.
- Add comparison mode for OpenRouter vs Ollama outputs.
- Add verifier outputs that support citation-backed and confidence-aware claims.

### Phase 4 - Advanced Retrieval and Reasoning

- Add semantic embeddings, then layer entity and temporal retrieval alongside SQLite keyword retrieval.
- Add reranking and confidence-weighted fusion beyond the current RRF hybrid fusion.
- Split runtime logic into planner, retriever, reasoner, and verifier agents.
- Add iterative retrieval when the system detects missing evidence.
- Add contradiction checks and calibrated confidence output.

### Phase 5 - Event and Pattern Intelligence

- Extract entities, temporal events, and relations from indexed content.
- Support timeline, recurrence, and multi-hop relation queries.
- Add pattern-detection flows for anomaly-like and sequence-based questions.
- Expose graph-style evidence trails in answers for deeper analysis.

### Phase 6 - UX and Portfolio Polish

- Improve chat UI, document browser, and source display.
- Add trace visibility and model/provider debugging.
- Refine branding, README, and screenshots for applications.
- Add Cloud Run deployment docs and provider matrix documentation.

### Phase 7 - Quality Upgrades

- Add a small evaluation set for answer quality.
- Add evaluations for retrieval quality, citation quality, contradiction handling, and confidence calibration.
- Tighten prompts and chunking based on demo results.

### Phase 8 - Deployment and Resume Proof

- Add Docker build and local Docker run instructions.
- Add a minimal Cloud Run deployment path.
- Verify the app can run with SQLite FTS/BM25 retrieval and optional local or external Qdrant vector retrieval.
- Ensure the final repo truthfully supports the target resume bullet.

## Definition of Done

- A user can upload documents and sync curated notes.
- The system can answer questions with visible sources.
- The app can switch between OpenRouter, Ollama, and Gemini for generation.
- n8n workflow automation is planned and should not be claimed as implemented until a real supporting workflow exists outside `reference-repo/`.
- The system supports SQLite FTS/BM25 retrieval now.
- Qdrant vector retrieval is implemented with Ollama semantic embeddings when configured, or local hashing fallback vectors for dependency-light demos; entity retrieval and temporal retrieval remain planned until structured extraction is implemented.
- The runtime uses distinct planning, retrieval, reasoning, and verification stages.
- Answers include confidence and chunk-level citations.
- The system can answer citation-backed questions over indexed chunks; temporal, multi-hop, and contradiction-sensitive workflows remain planned quality targets unless verified against implemented data paths.
- The backend exposes structured logs, `/health`, and `/ready` in a way suitable for Docker and Cloud Run demos.
- The backend has a documented Cloud Run deployment path.
- The project has a clean fintech/regtech presentation under the LexLedgerAI name.
- The repository is polished enough for resume, GitHub, and interview walkthrough use.

## Current Positioning

LexLedgerAI should be presented as:

- a self-hosted agentic RAG system
- a fintech/regtech document intelligence project
- a compliance-aware financial knowledge assistant
- a portfolio project built for strong architecture and strong storytelling
- a Cloud Run-deployable legal/regulatory RAG workspace with provider abstraction and verifier-backed citations

## Target Resume Claim

Built LexLedgerAI, a Cloud Run-deployable legal/regulatory RAG workspace with FastAPI, React, LangGraph-style agent orchestration, SQLite FTS/BM25 retrieval with optional Qdrant vector hybrid search using Ollama semantic embeddings or local fallback vectors, Gemini/OpenRouter/Ollama provider abstraction, structured query logging, and citation-backed verifier workflows.
