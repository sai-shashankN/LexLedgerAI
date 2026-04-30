from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    provider: str | None = None
    model: str | None = None
    limit: int = Field(default=6, ge=1, le=20)
    include_trace: bool = True


class ChatCitation(BaseModel):
    citation_id: int
    document_id: int
    chunk_id: int
    chunk_index: int
    source_name: str
    source_path: str | None = None
    source_type: str
    score: float
    excerpt: str


class ChatWorkflowTraceStep(BaseModel):
    node: str
    status: str
    duration_ms: float
    details: dict[str, object] = Field(default_factory=dict)


class ChatVerifierMetadata(BaseModel):
    citations_present: bool
    answer_supported_by_retrieved_evidence: bool
    cited_chunk_ids: list[int] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
    citations: list[ChatCitation]
    confidence: float = Field(ge=0.0, le=1.0)
    provider: str
    model: str
    workflow_trace: list[ChatWorkflowTraceStep]
    verifier: ChatVerifierMetadata
    retrieval_count: int
