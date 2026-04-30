# LexLedgerAI

LexLedgerAI is a self-hosted legal and regulatory RAG workspace with a FastAPI
backend, React status frontend, SQLite FTS retrieval, optional Qdrant vector
hybrid retrieval with Ollama semantic embeddings or local hashing fallback vectors, provider abstraction for
Ollama/OpenRouter/Gemini, structured request logging, and citation-backed
verifier workflows.

The current cloud story is intentionally narrow and resume-truthful: the backend
can be containerized and deployed to Google Cloud Run. This repository does not
include Kubernetes, Terraform, BigQuery, Pub/Sub, Firestore, Cloud SQL, CI/CD,
auth, or multi-tenancy.

## Current Status

Implemented now:

- FastAPI backend with `/health`, `/ready`, and structured request logs.
- SQLite metadata storage and FTS/BM25-style keyword retrieval.
- Ollama semantic embeddings for optional Qdrant vector indexing.
- Deterministic local hashing fallback vectors for explicit dependency-light demos.
- Upload/index support for text, markdown, and PDF content.
- Obsidian markdown folder sync through `POST /index/obsidian-sync`.
- Citation-backed `POST /chat` flow with planner, retriever, reasoner, verifier,
  confidence, provider/model metadata, and workflow trace output.
- Provider abstraction for Ollama, OpenRouter, and Gemini generation.
- Optional Qdrant vector retrieval with RRF fusion against SQLite FTS results.
- React frontend status page that summarizes backend capabilities.
- Dockerfile for the backend container, including Cloud Run `PORT` support.
- GCP Cloud Run deployment runbook in
  [docs/deployment-gcp.md](docs/deployment-gcp.md).

Planned or externalized:

- Full frontend analyst UX for chat, uploads, citations, traces, and provider
  switching.
- Persistent cloud metadata/vector storage for non-demo Cloud Run deployments.
- Auth, multi-tenancy, CI/CD, and broader cloud platform components only if the
  product scope changes.

## Project Structure

```text
LexLedgerAI/
  backend/
    app/
  frontend/
    src/
  docs/
    deployment-gcp.md
  .env.example
  Dockerfile
```

`reference-repo/` is read-only reference material and is not part of the active
runtime.

## Local Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Useful endpoints:

- `GET /health` and `GET /ready` return runtime dependency status.
- `GET /providers` returns configured provider status.
- `POST /providers/generate` performs direct provider generation.
- `POST /documents/upload` indexes JSON text or multipart file uploads.
- `GET /documents` lists indexed documents.
- `POST /retrieval/search` searches indexed chunks through SQLite FTS/BM25 and,
  when enabled, Qdrant vector retrieval.
- `POST /index/obsidian-sync` indexes markdown files from an Obsidian vault.
- `POST /chat` returns citation-backed answers with verifier metadata.

Example upload:

```json
{
  "source_name": "policy.md",
  "text": "Fiduciary duty requires the adviser to act in the client's best interest."
}
```

Example chat:

```json
{
  "query": "What does the policy say about fiduciary duty?",
  "provider": "gemini",
  "limit": 5,
  "include_trace": true
}
```

If a requested provider is unavailable or missing credentials, chat degrades to
conservative extractive answering from retrieved chunks instead of pretending a
provider call succeeded.

## Local Frontend

```powershell
cd frontend
npm install
npm run dev
```

The frontend is currently a truthful project status surface. It is not yet the
finished chat/upload workspace.

## Docker

Build the backend image from the repository root:

```bash
docker build -t lexledgerai-backend:local .
```

Run locally with Cloud Run-style `PORT`:

```bash
docker run --rm -p 8000:8000 \
  -e PORT=8000 \
  -e APP_ENV=development \
  -e SQLITE_PATH=/tmp/lexledgerai.db \
  -e QDRANT_ENABLED=false \
  lexledgerai-backend:local
```

Then visit `http://localhost:8000/health`.

## Cloud Run

The supported GCP path is one backend container on Cloud Run with environment
variables. See [docs/deployment-gcp.md](docs/deployment-gcp.md) for Docker build,
Artifact Registry push, and the official deploy shape:

```bash
gcloud run deploy SERVICE --image IMAGE_URL
```

Cloud Run container storage is ephemeral. The default SQLite-on-container setup
is demo-only; use external persistent metadata and vector services before
relying on stored documents in non-demo deployments.

## Provider Matrix

| Provider | Implemented role | Local development | Cloud Run notes |
| --- | --- | --- | --- |
| Ollama | Generation provider through `OLLAMA_BASE_URL`/`OLLAMA_MODEL`; semantic embedding provider through `EMBEDDING_PROVIDER=ollama` and `EMBEDDING_MODEL` | Works when a local Ollama server is running and the embedding model is pulled | `localhost` Ollama will not be reachable from Cloud Run; expose a reachable service or choose another provider/disable Qdrant vectors |
| OpenRouter | Hosted generation provider through `OPENROUTER_API_KEY` | Works with API key and model env vars | Suitable for Cloud Run when API key is set as an env var or secret |
| Gemini | Hosted generation provider through `GEMINI_API_KEY` | Works with API key and model env vars | Suitable for Cloud Run when API key is set as an env var or secret |

## Retrieval Status

SQLite FTS/BM25 retrieval is implemented and remains the fallback path for
indexed document chunks. When `QDRANT_ENABLED=true` and Qdrant is reachable, the
backend creates `QDRANT_COLLECTION`, embeds chunks with the configured embedding
provider, upserts one vector point per chunk, searches Qdrant for query vectors,
and fuses vector + FTS rankings with reciprocal rank fusion.

Semantic embeddings are implemented through Ollama embedding models. Recommended
local setup:

```powershell
ollama pull nomic-embed-text
$env:EMBEDDING_PROVIDER="ollama"
$env:EMBEDDING_MODEL="nomic-embed-text"
$env:EMBEDDING_DIM="768"
$env:QDRANT_ENABLED="true"
```

`EMBEDDING_PROVIDER=local_hashing` remains available for explicit dependency-light demos
and tests. It is deterministic, but it is not semantic. For Ollama semantic
embeddings, `EMBEDDING_DIM` must match the actual model vector size, and any
existing Qdrant collection must use the same vector size.

## Structured Logging

The backend emits one structured request log per request without logging request
bodies or full source text. The logging contract includes:

- `request_id`
- `event`
- `route`
- `method`
- `provider`
- `model`
- `query_length`
- `retrieval_count`
- `citation_count`
- `confidence`
- `latency_ms`
- `status`
- `error`

Startup logs also include SQLite path, Qdrant enabled status, and default
provider metadata.

## Environment

Copy `.env.example` for local configuration. Active runtime settings include:

- `APP_ENV`, `APP_HOST`, `APP_PORT`, and Cloud Run `PORT`.
- `SQLITE_PATH`, `QDRANT_ENABLED`, `QDRANT_URL`, `QDRANT_API_KEY`,
  `QDRANT_COLLECTION`, `QDRANT_TIMEOUT_SECONDS`, `EMBEDDING_PROVIDER`,
  `EMBEDDING_MODEL`, and `EMBEDDING_DIM`.
- `DEFAULT_PROVIDER` plus provider-specific Ollama, OpenRouter, and Gemini env
  vars.
- `OBSIDIAN_VAULT_PATH` for local markdown sync.
- `VITE_API_BASE_URL` for frontend API wiring when the frontend grows beyond the
  status page.
