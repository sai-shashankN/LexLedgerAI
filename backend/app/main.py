from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

from app.api import api_router
from app.core.database import SQLiteMetadataStore
from app.core.logging import configure_logging, get_logger
from app.core.qdrant import OptionalQdrantRetrievalAdapter, QdrantStatusProbe
from app.core.settings import Settings, get_settings
from app.services.providers import ProviderFactory


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Emit one structured log line per request without logging request bodies."""

    async def dispatch(self, request: Request, call_next):
        started = perf_counter()
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id

        logger = get_logger("http")

        try:
            response = await call_next(request)
        except Exception as exc:
            latency_ms = round((perf_counter() - started) * 1000, 2)
            logger.exception(
                "request.failed",
                extra=_request_log_extra(
                    request=request,
                    request_id=request_id,
                    latency_ms=latency_ms,
                    status="error",
                    error=exc.__class__.__name__,
                ),
            )
            raise

        latency_ms = round((perf_counter() - started) * 1000, 2)
        response.headers["X-Request-ID"] = request_id

        logger.info(
            "request.completed",
            extra=_request_log_extra(
                request=request,
                request_id=request_id,
                latency_ms=latency_ms,
                status=str(response.status_code),
                error=None,
            ),
        )
        return response


def _request_log_extra(
    *,
    request: Request,
    request_id: str,
    latency_ms: float,
    status: str,
    error: str | None,
) -> dict[str, object | None]:
    return {
        "request_id": request_id,
        "event": "http.request",
        "route": request.url.path,
        "method": request.method,
        "provider": getattr(request.state, "provider", None),
        "model": getattr(request.state, "model", None),
        "query_length": getattr(request.state, "query_length", None),
        "retrieval_count": getattr(request.state, "retrieval_count", None),
        "citation_count": getattr(request.state, "citation_count", None),
        "confidence": getattr(request.state, "confidence", None),
        "latency_ms": latency_ms,
        "status": status,
        "error": error,
    }


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        configure_logging(app_settings.log_level)
        logger = get_logger("startup")

        metadata_store = SQLiteMetadataStore(app_settings.sqlite_path)
        sqlite_status = metadata_store.initialize()

        qdrant_probe = QdrantStatusProbe(
            url=app_settings.qdrant_url,
            api_key=app_settings.qdrant_api_key,
            enabled=app_settings.qdrant_enabled,
            timeout_seconds=app_settings.qdrant_timeout_seconds,
        )
        qdrant_retrieval = OptionalQdrantRetrievalAdapter(
            qdrant_probe,
            collection_name=app_settings.qdrant_collection,
            embedding_provider=app_settings.embedding_provider,
            embedding_model=app_settings.embedding_model,
            embedding_dim=app_settings.embedding_dim,
            ollama_base_url=app_settings.ollama_base_url,
        )
        provider_factory = ProviderFactory(app_settings)

        app.state.settings = app_settings
        app.state.metadata_store = metadata_store
        app.state.qdrant_probe = qdrant_probe
        app.state.qdrant_retrieval = qdrant_retrieval
        app.state.provider_factory = provider_factory
        app.state.started_at = datetime.now(timezone.utc)
        app.state.startup_snapshot = {
            "sqlite": sqlite_status,
            "qdrant": qdrant_retrieval.status(),
            "providers": provider_factory.component_status(),
        }

        logger.info(
            "runtime.initialized",
            extra={
                "request_id": None,
                "event": "runtime.startup",
                "route": None,
                "method": None,
                "provider": None,
                "model": None,
                "query_length": None,
                "retrieval_count": None,
                "citation_count": None,
                "confidence": None,
                "latency_ms": None,
                "status": "ok",
                "error": None,
                "sqlite_path": str(app_settings.sqlite_path),
                "qdrant_enabled": app_settings.qdrant_enabled,
                "default_provider": provider_factory.default_provider,
            },
        )

        yield

    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        summary="Runtime foundation for legal and regulatory RAG workflows.",
        lifespan=lifespan,
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.include_router(api_router)

    @app.get("/")
    async def read_root() -> dict[str, object]:
        return {
            "name": app_settings.app_name,
            "phase": "Phase 8 - Semantic Embeddings",
            "status": "active-runtime",
            "implemented_now": [
                "FastAPI application factory",
                "SQLite metadata bootstrap",
                "optional Qdrant readiness checks",
                "structured request logging",
                "health and readiness endpoints",
                "provider inspection and generation abstraction",
                "document ingestion and SQLite FTS retrieval",
                "Ollama semantic embeddings or local hashing fallback for optional Qdrant vector retrieval",
                "hybrid Qdrant vector plus SQLite FTS retrieval with fallback",
                "Obsidian markdown folder sync",
                "citation-backed chat with planner/retriever/reasoner/verifier trace",
                "Cloud Run-ready backend container path",
            ],
            "planned_next": [
                "full frontend chat and document management workspace",
            ],
        }

    return app


app = create_app()
