from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.providers import (
    GenerateRequest,
    GenerateResponse,
    ProviderCatalogResponse,
)
from app.services.providers import ProviderError

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("", response_model=ProviderCatalogResponse)
async def list_providers(request: Request) -> ProviderCatalogResponse:
    provider_factory = request.app.state.provider_factory
    return ProviderCatalogResponse(
        default_provider=provider_factory.default_provider,
        providers=provider_factory.all_statuses(),
    )


@router.post("/generate", response_model=GenerateResponse)
async def generate(
    generate_request: GenerateRequest, request: Request
) -> GenerateResponse:
    request.state.provider = generate_request.provider
    request.state.model = generate_request.model
    request.state.query_length = len(generate_request.prompt)

    try:
        result = request.app.state.provider_factory.generate(
            prompt=generate_request.prompt,
            provider=generate_request.provider,
            model=generate_request.model,
        )
    except ProviderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.to_api_detail(),
        ) from exc

    request.state.provider = result.provider
    request.state.model = result.model
    return GenerateResponse(provider=result.provider, model=result.model, text=result.text)
