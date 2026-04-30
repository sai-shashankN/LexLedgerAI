from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class DocumentUploadRequest(BaseModel):
    source_name: str = Field(min_length=1, max_length=500)
    text: str = Field(min_length=1)
    source_path: str | None = Field(default=None, max_length=2000)
    source_type: str = Field(default="upload", max_length=80)
    mime_type: str | None = Field(default=None, max_length=200)


class DocumentSummary(BaseModel):
    id: int
    source_type: str
    source_name: str
    source_path: str | None = None
    mime_type: str | None = None
    content_sha256: str
    size_bytes: int
    chunk_count: int
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    documents: list[DocumentSummary]


class DocumentIngestResponse(BaseModel):
    document_id: int
    source_name: str
    source_path: str | None = None
    source_type: str
    chunk_count: int
    retrieval: str = "sqlite_fts"
    qdrant_status: str
    detail: str | None = None
