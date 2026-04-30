from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from app.models.indexing import ObsidianSyncRequest, ObsidianSyncResponse
from app.services.documents import DocumentIndexService, DocumentIngestionError

router = APIRouter(prefix="/index", tags=["indexing"])


@router.post("/obsidian-sync", response_model=ObsidianSyncResponse)
async def sync_obsidian(
    sync_request: ObsidianSyncRequest,
    request: Request,
) -> ObsidianSyncResponse:
    vault_path = sync_request.vault_path or request.app.state.settings.obsidian_vault_path
    if not vault_path:
        raise HTTPException(
            status_code=400,
            detail="Provide vault_path or set OBSIDIAN_VAULT_PATH.",
        )

    service = DocumentIndexService(
        store=request.app.state.metadata_store,
        qdrant=request.app.state.qdrant_retrieval,
    )
    try:
        result = service.sync_obsidian_folder(Path(vault_path).expanduser())
    except DocumentIngestionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return ObsidianSyncResponse(**result)
