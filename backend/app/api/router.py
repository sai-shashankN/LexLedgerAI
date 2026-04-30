from fastapi import APIRouter

from app.api.routes import (
    chat_router,
    documents_router,
    indexing_router,
    providers_router,
    retrieval_router,
    system_router,
)

api_router = APIRouter()
api_router.include_router(system_router)
api_router.include_router(providers_router)
api_router.include_router(documents_router)
api_router.include_router(indexing_router)
api_router.include_router(retrieval_router)
api_router.include_router(chat_router)
