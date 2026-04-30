from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Request, Response, status

from app.models.health import ComponentStatus, RuntimeStatusResponse

router = APIRouter(tags=["system"])


def _runtime_components(request: Request) -> dict[str, ComponentStatus]:
    sqlite_status = request.app.state.metadata_store.health_check()
    qdrant_status = request.app.state.qdrant_retrieval.status()
    provider_status = request.app.state.provider_factory.component_status()

    return {
        "sqlite": ComponentStatus(**sqlite_status),
        "qdrant": ComponentStatus(**qdrant_status),
        "providers": ComponentStatus(**provider_status),
    }


@router.get("/health", response_model=RuntimeStatusResponse)
async def health(request: Request) -> RuntimeStatusResponse:
    settings = request.app.state.settings
    components = _runtime_components(request)

    return RuntimeStatusResponse(
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        status="ok",
        ready=components["sqlite"].status == "ok",
        timestamp=datetime.now(timezone.utc),
        started_at=request.app.state.started_at,
        components=components,
    )


@router.get("/ready", response_model=RuntimeStatusResponse)
async def ready(request: Request, response: Response) -> RuntimeStatusResponse:
    settings = request.app.state.settings
    components = _runtime_components(request)

    sqlite_ready = components["sqlite"].status == "ok"
    providers_ready = components["providers"].status in {"ok", "degraded", "disabled"}
    overall_ready = sqlite_ready and providers_ready

    if not overall_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    overall_status = "ready" if overall_ready else "degraded"

    return RuntimeStatusResponse(
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        status=overall_status,
        ready=overall_ready,
        timestamp=datetime.now(timezone.utc),
        started_at=request.app.state.started_at,
        components=components,
    )
