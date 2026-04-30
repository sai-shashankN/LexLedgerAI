from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.chat import ChatRequest, ChatResponse
from app.services.agentic_chat import AgenticChatService
from app.services.documents import DocumentIngestionError, RetrievalService

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(chat_request: ChatRequest, request: Request) -> ChatResponse:
    request.state.query_length = len(chat_request.query)
    request.state.provider = chat_request.provider
    request.state.model = chat_request.model

    service = AgenticChatService(
        retrieval_service=RetrievalService(
            store=request.app.state.metadata_store,
            qdrant=request.app.state.qdrant_retrieval,
        ),
        provider_factory=request.app.state.provider_factory,
    )

    try:
        response = service.run(chat_request)
    except DocumentIngestionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    request.state.provider = response.provider
    request.state.model = response.model
    request.state.retrieval_count = response.retrieval_count
    request.state.citation_count = len(response.citations)
    request.state.confidence = response.confidence
    return response
