from __future__ import annotations

from pydantic import BaseModel, Field


class ObsidianSyncRequest(BaseModel):
    vault_path: str | None = Field(default=None, max_length=2000)


class ObsidianSyncResponse(BaseModel):
    vault_path: str
    indexed_documents: int
    skipped_files: int
    document_ids: list[int]
    detail: str | None = None
