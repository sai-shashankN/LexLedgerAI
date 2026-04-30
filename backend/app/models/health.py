from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ComponentStatus(BaseModel):
    status: str
    enabled: bool
    optional: bool
    detail: str | None = None
    path: str | None = None
    url: str | None = None
    schema_version: str | None = None
    collections_count: int | None = None
    collection: str | None = None
    embedding_provider: str | None = None
    embedding_model: str | None = None
    embedding_dim: int | None = None
    vector_search_available: bool | None = None
    default_provider: str | None = None
    available: int | None = None
    providers: dict[str, object] | None = None


class RuntimeStatusResponse(BaseModel):
    service: str
    version: str
    environment: str
    status: str
    ready: bool
    timestamp: datetime
    started_at: datetime
    components: dict[str, ComponentStatus]
