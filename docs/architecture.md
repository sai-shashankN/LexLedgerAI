# LexLedgerAI Architecture Snapshot

## Implemented Now

- FastAPI runtime with health and readiness endpoints.
- SQLite metadata storage and FTS/BM25-style keyword retrieval.
- Optional Qdrant vector retrieval with Ollama semantic embeddings or local hashing fallback vectors, plus RRF fusion.
- Document ingestion for text, markdown, and PDF uploads.
- Obsidian markdown folder sync.
- Optional Qdrant readiness checks, collection management, vector upsert, and search.
- Health/readiness exposes embedding provider, model, dimension, and vector-search availability; optional Qdrant or Ollama embedding outages leave SQLite FTS/BM25 available.
- Provider abstraction for Gemini, OpenRouter, and Ollama generation.
- Citation-backed chat flow with planner, retriever, reasoner, verifier, and trace metadata.
- Structured request logging with retrieval, citation, provider, confidence, and latency fields.
- Docker backend container path suitable for Cloud Run.

## Planned or Externalized

- Additional hosted or domain-specialized embedding providers beyond the current Ollama/local fallback choices.
- Production frontend chat and document management UX.
- Persistent cloud metadata and vector services for non-demo deployments.
- Authentication and multi-user controls if product scope expands.

## Deployment Boundary

The supported cloud story is intentionally narrow: one backend container on
Cloud Run with environment-variable configuration. Kubernetes, Terraform,
BigQuery, Pub/Sub, Firestore, Cloud SQL, and CI/CD are out of scope for this
phase.
