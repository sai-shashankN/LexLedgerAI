"""System and feature route modules for LexLedgerAI."""

from app.api.routes.system import router as system_router
from app.api.routes.providers import router as providers_router
from app.api.routes.documents import router as documents_router
from app.api.routes.indexing import router as indexing_router
from app.api.routes.retrieval import router as retrieval_router
from app.api.routes.chat import router as chat_router

__all__ = [
    "chat_router",
    "documents_router",
    "indexing_router",
    "providers_router",
    "retrieval_router",
    "system_router",
]
