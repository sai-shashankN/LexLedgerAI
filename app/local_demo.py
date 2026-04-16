from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import fitz
import httpx


STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "was",
    "what",
    "which",
    "who",
    "with",
}


@dataclass
class ChunkRecord:
    chunk_id: str
    document_name: str
    page: int
    text: str


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-']+", text.lower())
    return [token for token in tokens if token not in STOP_WORDS and len(token) > 2]


class DemoIndex:
    def __init__(self, index_path: str | Path) -> None:
        self.index_path = Path(index_path)
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self._chunks: list[ChunkRecord] = self._load_chunks()

    def _load_chunks(self) -> list[ChunkRecord]:
        if not self.index_path.exists():
            return []
        raw = json.loads(self.index_path.read_text(encoding="utf-8"))
        return [ChunkRecord(**item) for item in raw.get("chunks", [])]

    def _save(self) -> None:
        payload = {"chunks": [asdict(chunk) for chunk in self._chunks]}
        self.index_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def ingest_pdf(self, pdf_path: str | Path) -> dict[str, Any]:
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {path}")

        document = fitz.open(path)
        chunks: list[ChunkRecord] = []
        for page_index in range(len(document)):
            page_text = document[page_index].get_text("text").strip()
            if not page_text:
                continue
            fragments = self._split_text(page_text)
            for fragment_index, fragment in enumerate(fragments, start=1):
                chunks.append(
                    ChunkRecord(
                        chunk_id=f"{path.stem}-p{page_index + 1}-c{fragment_index}",
                        document_name=path.name,
                        page=page_index + 1,
                        text=fragment,
                    )
                )

        self._chunks = [chunk for chunk in self._chunks if chunk.document_name != path.name]
        self._chunks.extend(chunks)
        self._save()
        return {
            "document_name": path.name,
            "page_count": len(document),
            "chunk_count": len(chunks),
        }

    def list_documents(self) -> list[dict[str, Any]]:
        grouped: dict[str, dict[str, Any]] = {}
        for chunk in self._chunks:
            bucket = grouped.setdefault(
                chunk.document_name,
                {"document_name": chunk.document_name, "chunk_count": 0, "pages": set()},
            )
            bucket["chunk_count"] += 1
            bucket["pages"].add(chunk.page)
        results: list[dict[str, Any]] = []
        for item in grouped.values():
            results.append(
                {
                    "document_name": item["document_name"],
                    "chunk_count": item["chunk_count"],
                    "pages": sorted(item["pages"]),
                }
            )
        return sorted(results, key=lambda item: item["document_name"])

    def search(self, question: str, top_k: int = 3) -> list[dict[str, Any]]:
        query_tokens = _tokenize(question)
        if not query_tokens:
            return []

        scored: list[dict[str, Any]] = []
        query_counter = Counter(query_tokens)
        for chunk in self._chunks:
            chunk_tokens = _tokenize(chunk.text)
            if not chunk_tokens:
                continue
            chunk_counter = Counter(chunk_tokens)
            score = self._cosine_similarity(query_counter, chunk_counter)
            overlap = sorted(set(query_tokens) & set(chunk_tokens))
            if overlap:
                score += min(0.15, 0.03 * len(overlap))
            if score <= 0:
                continue
            scored.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "document_name": chunk.document_name,
                    "page": chunk.page,
                    "score": round(score, 4),
                    "matched_terms": overlap[:8],
                    "excerpt": chunk.text[:450],
                    "text": chunk.text,
                }
            )

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]

    def _split_text(self, text: str, max_chars: int = 900) -> list[str]:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        if not paragraphs:
            paragraphs = [text]
        chunks: list[str] = []
        current = ""
        for paragraph in paragraphs:
            if len(current) + len(paragraph) + 2 <= max_chars:
                current = f"{current}\n\n{paragraph}".strip()
                continue
            if current:
                chunks.append(current)
            if len(paragraph) <= max_chars:
                current = paragraph
                continue
            sentences = re.split(r"(?<=[.!?])\s+", paragraph)
            current = ""
            for sentence in sentences:
                if len(current) + len(sentence) + 1 <= max_chars:
                    current = f"{current} {sentence}".strip()
                else:
                    if current:
                        chunks.append(current)
                    current = sentence.strip()
            if current:
                chunks.append(current)
                current = ""
        if current:
            chunks.append(current)
        return chunks

    def _cosine_similarity(self, left: Counter[str], right: Counter[str]) -> float:
        numerator = sum(left[token] * right[token] for token in set(left) & set(right))
        if numerator == 0:
            return 0.0
        left_norm = math.sqrt(sum(value * value for value in left.values()))
        right_norm = math.sqrt(sum(value * value for value in right.values()))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return numerator / (left_norm * right_norm)


def build_reasoning_trace(question: str, retrieval_hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lowered = question.lower()
    if any(token in lowered for token in ["eligibility", "can i", "allowed", "qualify", "rule"]):
        question_type = "rule_check"
    elif any(token in lowered for token in ["compare", "difference", "versus", "vs"]):
        question_type = "comparison"
    else:
        question_type = "fact_lookup"

    trace = [
        {
            "step": "question_analysis",
            "details": {
                "question_type": question_type,
                "keywords": _tokenize(question)[:10],
            },
        },
        {
            "step": "retrieval",
            "details": {
                "top_chunks": [
                    {
                        "chunk_id": item["chunk_id"],
                        "document_name": item["document_name"],
                        "page": item["page"],
                        "score": item["score"],
                        "matched_terms": item["matched_terms"],
                    }
                    for item in retrieval_hits
                ],
            },
        },
    ]
    return trace


def build_context_block(retrieval_hits: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for hit in retrieval_hits:
        lines.append(
            f"[{hit['document_name']} p.{hit['page']} score={hit['score']}] {hit['excerpt']}"
        )
    return "\n\n".join(lines)


async def generate_answer(question: str, retrieval_hits: list[dict[str, Any]], provider: str = "local") -> dict[str, Any]:
    if provider == "local":
        return {"answer": local_answer(question, retrieval_hits), "provider": "local"}
    if provider == "openrouter":
        return {"answer": await openrouter_answer(question, retrieval_hits), "provider": "openrouter"}
    if provider == "ollama":
        return {"answer": await ollama_answer(question, retrieval_hits), "provider": "ollama"}
    raise ValueError(f"Unsupported provider: {provider}")


def local_answer(question: str, retrieval_hits: list[dict[str, Any]]) -> str:
    if not retrieval_hits:
        return "I could not find grounded evidence in the ingested PDFs for that question."

    citations = ", ".join(
        f"{item['document_name']} p.{item['page']}" for item in retrieval_hits[:3]
    )
    supporting_lines = []
    for item in retrieval_hits[:3]:
        sentence = item["excerpt"].split(". ")[0].strip()
        if sentence:
            supporting_lines.append(sentence.rstrip(".") + ".")
    supporting_text = " ".join(supporting_lines)
    return (
        f"Based on {citations}, the most relevant evidence is: {supporting_text} "
        f"This answer is extractive and grounded only in the retrieved text for the question: '{question}'."
    )


async def openrouter_answer(question: str, retrieval_hits: list[dict[str, Any]]) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY")
    model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY is not set")

    prompt = (
        "Answer the user's question using only the retrieved legal or financial context. "
        "Be concise, cite page references inline, and say when the context is insufficient.\n\n"
        f"Question:\n{question}\n\n"
        f"Retrieved context:\n{build_context_block(retrieval_hits)}"
    )
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.0,
            },
        )
        response.raise_for_status()
        payload = response.json()
    return str(payload["choices"][0]["message"]["content"]).strip()


async def ollama_answer(question: str, retrieval_hits: list[dict[str, Any]]) -> str:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    prompt = (
        "Answer the user's question using only the retrieved legal or financial context. "
        "Be concise, cite page references inline, and say when the context is insufficient.\n\n"
        f"Question:\n{question}\n\n"
        f"Retrieved context:\n{build_context_block(retrieval_hits)}"
    )
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{base_url}/api/chat",
            json={
                "model": model,
                "stream": False,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        response.raise_for_status()
        payload = response.json()
    return str(payload["message"]["content"]).strip()
