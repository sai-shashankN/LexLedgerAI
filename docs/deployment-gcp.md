# GCP Cloud Run Deployment

This runbook documents the narrow deployment path for the LexLedgerAI backend:
one FastAPI container on Cloud Run, configured by environment variables. It does
not add Kubernetes, Terraform, BigQuery, Pub/Sub, Firestore, Cloud SQL, or CI/CD.

## What This Deploys

- FastAPI backend container from the repository `Dockerfile`.
- SQLite metadata stored inside the container filesystem by default.
- Optional Qdrant vector retrieval against a local or external Qdrant service.
- Semantic embeddings through Ollama embedding models when an Ollama endpoint is reachable.
- Provider abstraction for Ollama, OpenRouter, and Gemini.

Cloud Run container storage is ephemeral. The default SQLite path is acceptable
for demos and smoke tests only. For non-demo use, move metadata and vector
storage to persistent external services before relying on stored documents.

## Build Locally

From the repository root:

```bash
docker build -t lexledgerai-backend:local .
```

Run locally with Cloud Run-style port injection:

```bash
docker run --rm -p 8000:8000 \
  -e PORT=8000 \
  -e APP_ENV=development \
  -e SQLITE_PATH=/tmp/lexledgerai.db \
  -e QDRANT_ENABLED=false \
  lexledgerai-backend:local
```

Then check:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

## gcloud Assumptions

These commands assume:

- Google Cloud SDK is installed.
- You are authenticated with `gcloud auth login`.
- A project is selected with `gcloud config set project PROJECT_ID`.
- Cloud Run and Artifact Registry APIs are enabled.
- You have permission to push images and deploy Cloud Run services.

Set reusable shell variables:

```bash
PROJECT_ID=your-gcp-project
REGION=us-central1
REPOSITORY=lexledgerai
SERVICE=lexledgerai-backend
IMAGE=${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${SERVICE}:latest
```

Create an Artifact Registry Docker repository if needed:

```bash
gcloud artifacts repositories create ${REPOSITORY} \
  --repository-format=docker \
  --location=${REGION} \
  --description="LexLedgerAI container images"
```

Configure Docker auth:

```bash
gcloud auth configure-docker ${REGION}-docker.pkg.dev
```

Build and push:

```bash
docker build -t ${IMAGE} .
docker push ${IMAGE}
```

Deploy to Cloud Run:

```bash
gcloud run deploy ${SERVICE} \
  --image ${IMAGE} \
  --region ${REGION} \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars APP_ENV=production,LOG_LEVEL=INFO,SQLITE_PATH=/tmp/lexledgerai.db,QDRANT_ENABLED=false,DEFAULT_PROVIDER=gemini
```

For authenticated demos, omit `--allow-unauthenticated` and configure IAM
outside this project. This phase does not implement application auth.

## Runtime Environment Variables

Required for the container to start:

- `PORT`: injected by Cloud Run; defaults to `8000` for local Docker runs.
- `APP_ENV`: `development`, `production`, or another environment label.
- `SQLITE_PATH`: local SQLite file path. Use `/tmp/lexledgerai.db` on Cloud Run
  only for ephemeral demos.
- `QDRANT_ENABLED`: `false` unless an external Qdrant URL is reachable.
- `DEFAULT_PROVIDER`: one of `ollama`, `openrouter`, or `gemini`.

Provider-specific variables:

- `GEMINI_API_KEY` and `GEMINI_MODEL` for Gemini generation.
- `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, and `OPENROUTER_BASE_URL` for
  OpenRouter generation.
- `OLLAMA_BASE_URL` and `OLLAMA_MODEL` for Ollama generation. A local
  `localhost` Ollama endpoint will not work from Cloud Run unless you expose a
  reachable external service.

Qdrant variables:

- `QDRANT_URL`: external Qdrant HTTP URL, such as a managed or VM-hosted service.
- `QDRANT_API_KEY`: optional API key for protected Qdrant endpoints.
- `QDRANT_COLLECTION`: collection name for indexed chunk vectors.
- `QDRANT_TIMEOUT_SECONDS`: readiness timeout.
- `EMBEDDING_PROVIDER`: `ollama` for semantic embeddings or `local_hashing` for fallback/demo vectors.
- `EMBEDDING_MODEL`: Ollama embedding model name, such as `nomic-embed-text`.
- `EMBEDDING_DIM`: vector dimension. Use `768` for `nomic-embed-text` unless the chosen model differs.

## Qdrant Notes

Local development can run with `QDRANT_ENABLED=false` and still use SQLite
FTS/BM25 retrieval. You can point `QDRANT_URL` to `http://localhost:6333` for
local vector retrieval checks when Qdrant is running.

Cloud Run cannot reach your laptop's `localhost`. For Cloud Run demos, either
keep `QDRANT_ENABLED=false` or provide an external Qdrant URL. Semantic
embeddings on Cloud Run also require a reachable Ollama endpoint; a laptop
`localhost` Ollama server will not work from Cloud Run. If no reachable Ollama
embedding endpoint is available, keep `EMBEDDING_PROVIDER=local_hashing` for a
non-semantic demo vector path or disable Qdrant vectors.

Recommended local semantic setup:

```bash
ollama pull nomic-embed-text
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIM=768
```

## Scope Boundaries

This deployment path intentionally excludes:

- Kubernetes.
- Terraform or other infrastructure-as-code.
- BigQuery, Pub/Sub, Firestore, Cloud SQL, or managed database wiring.
- CI/CD pipelines.
- Application authentication or multi-tenancy.
