from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.local_demo import DemoIndex, build_reasoning_trace, generate_answer


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
INDEX_PATH = DATA_DIR / "demo_index.json"
DEFAULT_PDF = DATA_DIR / "raw_pdf" / "RBI Master Direction KYC.pdf"

app = FastAPI(
    title="LexLedgerAI Demo API",
    description="Local PDF ingest and retrieval-trace demo with provider switching for OpenRouter and Ollama.",
    version="0.1.0",
)
demo_index = DemoIndex(INDEX_PATH)


class IngestRequest(BaseModel):
    pdf_path: str = Field(default=str(DEFAULT_PDF))


class AskRequest(BaseModel):
    question: str
    provider: Literal["local", "openrouter", "ollama"] = "local"
    top_k: int = Field(default=3, ge=1, le=5)


@app.get("/")
def root() -> dict[str, object]:
    return {
        "name": "LexLedgerAI Demo API",
        "status": "ready",
        "default_pdf": str(DEFAULT_PDF),
        "documents_indexed": len(demo_index.list_documents()),
        "routes": {
            "health": "/health",
            "ingest": "/api/demo/ingest",
            "ask": "/api/demo/ask",
            "documents": "/api/demo/documents",
        },
    }


@app.get("/health")
def health() -> dict[str, object]:
    return {"status": "ok", "documents_indexed": len(demo_index.list_documents())}


@app.get("/api/demo/documents")
def list_documents() -> dict[str, object]:
    return {"documents": demo_index.list_documents()}


@app.post("/api/demo/ingest")
def ingest_pdf(request: IngestRequest) -> dict[str, object]:
    try:
        result = demo_index.ingest_pdf(request.pdf_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF ingest failed: {exc}") from exc
    return {
        "message": "PDF ingested successfully",
        "index_path": str(INDEX_PATH),
        **result,
    }


@app.post("/api/demo/ask")
async def ask_question(request: AskRequest) -> dict[str, object]:
    retrieval_hits = demo_index.search(request.question, top_k=request.top_k)
    reasoning_trace = build_reasoning_trace(request.question, retrieval_hits)
    try:
        answer_bundle = await generate_answer(
            question=request.question,
            retrieval_hits=retrieval_hits,
            provider=request.provider,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Answer generation failed: {exc}") from exc

    return {
        "question": request.question,
        "provider": answer_bundle["provider"],
        "answer": answer_bundle["answer"],
        "retrieval_trace": [
            {
                "chunk_id": item["chunk_id"],
                "document_name": item["document_name"],
                "page": item["page"],
                "score": item["score"],
                "matched_terms": item["matched_terms"],
                "excerpt": item["excerpt"],
            }
            for item in retrieval_hits
        ],
        "reasoning_trace": reasoning_trace,
    }
