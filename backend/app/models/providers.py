from __future__ import annotations

from pydantic import BaseModel, Field


class ProviderStatus(BaseModel):
    name: str
    aliases: list[str] = Field(default_factory=list)
    status: str
    configured: bool
    optional: bool = True
    model: str | None = None
    base_url: str | None = None
    detail: str | None = None


class ProviderCatalogResponse(BaseModel):
    default_provider: str
    providers: dict[str, ProviderStatus]


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    provider: str | None = None
    model: str | None = None


class GenerateResponse(BaseModel):
    provider: str
    model: str
    text: str
