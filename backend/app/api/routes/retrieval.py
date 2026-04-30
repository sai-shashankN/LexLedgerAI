from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.retrieval import RetrievalSearchRequest, RetrievalSearchResponse
from app.services.documents import DocumentIngestionError, RetrievalService

router = APIRouter(prefix="/retrieval", tags=["retrieval"])


@router.post("/search", response_model=RetrievalSearchResponse)
async def search_retrieval(
    search_request: RetrievalSearchRequest,
    request: Request,
) -> RetrievalSearchResponse:
    request.state.query_length = len(search_request.query)
    service = RetrievalService(
        store=request.app.state.metadata_store,
        qdrant=request.app.state.qdrant_retrieval,
    )
    try:
        result = service.search(
            query=search_request.query,
            limit=search_request.limit,
            include_text=search_request.include_text,
        )
    except DocumentIngestionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    request.state.retrieval_count = len(result["results"])
    return RetrievalSearchResponse(**result)
