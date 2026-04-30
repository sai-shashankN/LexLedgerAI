from __future__ import annotations

from pydantic import BaseModel, Field


class RetrievalSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=8, ge=1, le=50)
    include_text: bool = True


class RetrievedChunk(BaseModel):
    document_id: int
    chunk_id: int
    chunk_index: int
    score: float
    fts_score: float | None = None
    vector_score: float | None = None
    retrieval_source: str = "sqlite_fts"
    source_name: str
    source_path: str | None = None
    source_type: str
    preview: str
    text: str | None = None


class RetrievalSearchResponse(BaseModel):
    query: str
    retrieval_mode: str
    qdrant_status: str
    vector_search_available: bool = False
    results: list[RetrievedChunk]
