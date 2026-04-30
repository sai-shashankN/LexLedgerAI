from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import ValidationError

from app.models.documents import (
    DocumentIngestResponse,
    DocumentListResponse,
    DocumentSummary,
    DocumentUploadRequest,
)
from app.services.documents import DocumentIndexService, DocumentIngestionError

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentIngestResponse)
async def upload_document(request: Request) -> DocumentIngestResponse:
    service = _document_service(request)

    try:
        content_type = request.headers.get("content-type", "")
        if "multipart/form-data" in content_type:
            indexed = await _index_multipart_upload(request=request, service=service)
        else:
            payload = DocumentUploadRequest.model_validate(await request.json())
            indexed = service.index_text(
                text=payload.text,
                source_name=payload.source_name,
                source_path=payload.source_path,
                source_type=payload.source_type,
                mime_type=payload.mime_type,
            )
    except DocumentIngestionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON request body.") from exc

    return DocumentIngestResponse(
        document_id=indexed.document_id,
        source_name=indexed.source_name,
        source_path=indexed.source_path,
        source_type=indexed.source_type,
        chunk_count=indexed.chunk_count,
        retrieval=indexed.retrieval,
        qdrant_status=indexed.qdrant_status,
        detail=indexed.qdrant_detail or "Indexed for SQLite FTS retrieval.",
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    request: Request,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> DocumentListResponse:
    documents = _document_service(request).list_documents(limit=limit, offset=offset)
    return DocumentListResponse(
        documents=[DocumentSummary.model_validate(document) for document in documents]
    )


async def _index_multipart_upload(
    *, request: Request, service: DocumentIndexService
):
    form = await request.form()
    upload = form.get("file")
    if upload is None or not hasattr(upload, "read"):
        raise DocumentIngestionError(
            "Multipart upload requires a file field named 'file'.",
            status_code=422,
        )

    content = await upload.read()
    source_name = str(getattr(upload, "filename", "") or form.get("source_name") or "")
    if not source_name:
        raise DocumentIngestionError("Uploaded file must have a filename.", status_code=422)

    source_path = form.get("source_path")
    mime_type = str(getattr(upload, "content_type", "") or "") or None
    return service.index_bytes(
        content=content,
        source_name=source_name,
        source_path=str(source_path) if source_path else None,
        source_type=str(form.get("source_type") or "upload"),
        mime_type=mime_type,
    )


def _document_service(request: Request) -> DocumentIndexService:
    return DocumentIndexService(
        store=request.app.state.metadata_store,
        qdrant=request.app.state.qdrant_retrieval,
    )
