from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.database import SQLiteMetadataStore
from app.core.qdrant import OptionalQdrantRetrievalAdapter


SUPPORTED_TEXT_SUFFIXES = {".md", ".markdown", ".txt"}
SUPPORTED_PDF_SUFFIXES = {".pdf"}
DEFAULT_CHUNK_CHARS = 1200
DEFAULT_CHUNK_OVERLAP = 180
FTS_STOPWORDS = {
    "about",
    "after",
    "also",
    "and",
    "are",
    "can",
    "could",
    "does",
    "for",
    "from",
    "have",
    "how",
    "into",
    "say",
    "says",
    "that",
    "the",
    "their",
    "there",
    "this",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "will",
    "with",
    "would",
}


class DocumentIngestionError(Exception):
    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class IndexedDocument:
    document_id: int
    chunk_count: int
    source_name: str
    source_path: str | None
    source_type: str
    retrieval: str
    qdrant_status: str
    qdrant_detail: str | None = None


class DocumentIndexService:
    def __init__(
        self,
        *,
        store: SQLiteMetadataStore,
        qdrant: OptionalQdrantRetrievalAdapter,
    ) -> None:
        self.store = store
        self.qdrant = qdrant

    def index_text(
        self,
        *,
        text: str,
        source_name: str,
        source_type: str,
        source_path: str | None = None,
        mime_type: str | None = None,
        replace_source_path: bool = False,
    ) -> IndexedDocument:
        normalized_text = _normalize_text(text)
        if not normalized_text:
            raise DocumentIngestionError(
                "Document text is empty after extraction.",
                status_code=422,
            )

        chunks = _chunk_text(normalized_text)
        if not chunks:
            raise DocumentIngestionError(
                "Document did not produce any indexable chunks.",
                status_code=422,
            )

        encoded = normalized_text.encode("utf-8")
        if replace_source_path and source_path:
            self.qdrant.delete_by_source_path(source_path)

        result = self.store.insert_document_with_chunks(
            source_type=source_type,
            source_name=source_name,
            source_path=source_path,
            mime_type=mime_type,
            content_sha256=hashlib.sha256(encoded).hexdigest(),
            size_bytes=len(encoded),
            chunks=chunks,
            replace_source_path=replace_source_path,
        )
        qdrant_result = self.qdrant.upsert_chunks(
            chunks=result["chunks"],
            source_name=source_name,
            source_path=source_path,
            source_type=source_type,
        )
        vector_available = bool(qdrant_result.get("vector_search_available"))
        return IndexedDocument(
            document_id=result["document_id"],
            chunk_count=result["chunk_count"],
            source_name=source_name,
            source_path=source_path,
            source_type=source_type,
            retrieval="hybrid_qdrant_sqlite_fts" if vector_available else "sqlite_fts",
            qdrant_status=str(qdrant_result["status"]),
            qdrant_detail=(
                str(qdrant_result["detail"])
                if qdrant_result.get("detail") is not None
                else None
            ),
        )

    def index_bytes(
        self,
        *,
        content: bytes,
        source_name: str,
        source_type: str,
        source_path: str | None = None,
        mime_type: str | None = None,
        replace_source_path: bool = False,
    ) -> IndexedDocument:
        text = extract_text_from_bytes(content=content, source_name=source_name)
        return self.index_text(
            text=text,
            source_name=source_name,
            source_type=source_type,
            source_path=source_path,
            mime_type=mime_type,
            replace_source_path=replace_source_path,
        )

    def list_documents(self, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        return self.store.list_documents(limit=limit, offset=offset)

    def sync_obsidian_folder(self, vault_path: Path) -> dict[str, object]:
        if not vault_path.exists() or not vault_path.is_dir():
            raise DocumentIngestionError(
                f"Obsidian vault path does not exist or is not a directory: {vault_path}",
                status_code=400,
            )

        resolved_vault_path = vault_path.resolve()
        indexed_ids: list[int] = []
        skipped = 0
        for note_path in sorted(vault_path.rglob("*.md")):
            if note_path.is_symlink() or not note_path.is_file():
                skipped += 1
                continue

            try:
                resolved_note_path = note_path.resolve()
            except OSError:
                skipped += 1
                continue

            if not resolved_note_path.is_relative_to(resolved_vault_path):
                skipped += 1
                continue

            try:
                text = note_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                skipped += 1
                continue

            try:
                indexed = self.index_text(
                    text=text,
                    source_name=note_path.name,
                    source_path=str(resolved_note_path),
                    source_type="obsidian",
                    mime_type="text/markdown",
                    replace_source_path=True,
                )
            except DocumentIngestionError as exc:
                if exc.status_code == 422:
                    skipped += 1
                    continue
                raise
            indexed_ids.append(indexed.document_id)

        return {
            "vault_path": str(resolved_vault_path),
            "indexed_documents": len(indexed_ids),
            "skipped_files": skipped,
            "document_ids": indexed_ids,
        }


class RetrievalService:
    def __init__(
        self,
        *,
        store: SQLiteMetadataStore,
        qdrant: OptionalQdrantRetrievalAdapter,
    ) -> None:
        self.store = store
        self.qdrant = qdrant

    def search(
        self, *, query: str, limit: int, include_text: bool
    ) -> dict[str, object]:
        fts_query = _to_fts_query(query, allow_empty=True)
        vector_search = self.qdrant.search(query, limit=limit * 3)
        qdrant_status = vector_search
        vector_available = bool(vector_search.get("vector_search_available"))
        vector_hits = _vector_hits_by_chunk_id(
            list(vector_search.get("results") or [])
        )

        try:
            rows = (
                self.store.search_chunks(fts_query=fts_query, limit=limit * 3)
                if fts_query
                else []
            )
        except sqlite3.Error as exc:
            raise DocumentIngestionError(
                "SQLite retrieval failed for this query.",
                status_code=500,
            ) from exc

        if not fts_query and not vector_available:
            raise DocumentIngestionError(
                "Search query has no searchable terms.",
                status_code=422,
            )

        results = _fuse_results(
            fts_rows=rows,
            vector_hits=vector_hits,
            hydrated_vector_rows=self.store.hydrate_chunks_by_ids(
                list(vector_hits.keys())
            ),
            limit=limit,
            include_text=include_text,
        )

        if vector_available:
            retrieval_mode = "hybrid_qdrant_sqlite_fts"
        else:
            retrieval_mode = "sqlite_fts_bm25"

        return {
            "query": query,
            "retrieval_mode": retrieval_mode,
            "qdrant_status": str(qdrant_status["status"]),
            "vector_search_available": vector_available,
            "results": results,
        }


def extract_text_from_bytes(*, content: bytes, source_name: str) -> str:
    suffix = Path(source_name).suffix.lower()
    if suffix in SUPPORTED_TEXT_SUFFIXES:
        return _decode_text(content)
    if suffix in SUPPORTED_PDF_SUFFIXES:
        return _extract_pdf_text(content)
    raise DocumentIngestionError(
        "Unsupported document type. Supported extensions are .txt, .md, .markdown, and .pdf.",
        status_code=415,
    )


def _decode_text(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("utf-8", errors="replace")


def _extract_pdf_text(content: bytes) -> str:
    try:
        from io import BytesIO

        from pypdf import PdfReader
    except ImportError as exc:
        raise DocumentIngestionError(
            "PDF upload requires the optional pypdf dependency.",
            status_code=501,
        ) from exc

    try:
        reader = PdfReader(BytesIO(content))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as exc:
        raise DocumentIngestionError(
            "PDF text extraction failed for this file.",
            status_code=422,
        ) from exc


def _normalize_text(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text.replace("\r\n", "\n").replace("\r", "\n")).strip()


def _chunk_text(
    text: str,
    *,
    max_chars: int = DEFAULT_CHUNK_CHARS,
    overlap_chars: int = DEFAULT_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    start = 0
    index = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + max_chars, text_length)
        if end < text_length:
            split_at = max(text.rfind("\n\n", start, end), text.rfind(". ", start, end))
            if split_at > start + max_chars // 2:
                end = split_at + 1

        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append(
                {
                    "chunk_index": index,
                    "text": chunk_text,
                    "char_start": start,
                    "char_end": end,
                    "token_estimate": max(1, len(chunk_text.split())),
                    "metadata_json": json.dumps({"chunker": "char_window_v1"}),
                }
            )
            index += 1

        if end >= text_length:
            break
        next_start = end - overlap_chars
        start = next_start if next_start > start else end

    return chunks


def _to_fts_query(query: str, *, allow_empty: bool = False) -> str:
    terms = [
        term
        for term in re.findall(r"[\w]+", query.lower())
        if len(term) > 2 and term not in FTS_STOPWORDS
    ]
    if not terms:
        if allow_empty:
            return ""
        raise DocumentIngestionError("Search query has no searchable terms.", status_code=422)
    return " OR ".join(f"{term}*" for term in terms[:8])


def _score_from_bm25(rank: object) -> float:
    value = float(rank)
    if value < 0:
        return round(abs(value), 6)
    return round(1.0 / (1.0 + value), 6)


def _preview(text: str, *, max_chars: int = 280) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= max_chars:
        return compact
    return f"{compact[: max_chars - 1].rstrip()}..."


def _vector_hits_by_chunk_id(
    hits: list[dict[str, Any]],
) -> dict[int, dict[str, Any]]:
    by_chunk_id: dict[int, dict[str, Any]] = {}
    for rank, hit in enumerate(hits):
        payload = hit.get("payload") or {}
        chunk_id = payload.get("chunk_id") or hit.get("point_id")
        if chunk_id is None:
            continue
        by_chunk_id[int(chunk_id)] = {
            "rank": rank,
            "score": float(hit.get("score") or 0.0),
            "payload": payload,
        }
    return by_chunk_id


def _fuse_results(
    *,
    fts_rows: list[dict[str, Any]],
    vector_hits: dict[int, dict[str, Any]],
    hydrated_vector_rows: dict[int, dict[str, Any]],
    limit: int,
    include_text: bool,
) -> list[dict[str, Any]]:
    row_by_chunk_id: dict[int, dict[str, Any]] = {}
    fts_scores: dict[int, float] = {}
    fts_ranks: dict[int, int] = {}

    for rank, row in enumerate(fts_rows):
        chunk_id = int(row["chunk_id"])
        row_by_chunk_id[chunk_id] = row
        fts_scores[chunk_id] = _score_from_bm25(row["rank"])
        fts_ranks[chunk_id] = rank

    for chunk_id, row in hydrated_vector_rows.items():
        row_by_chunk_id.setdefault(chunk_id, row)

    fused_scores: dict[int, float] = {}
    for chunk_id, hit in vector_hits.items():
        fused_scores[chunk_id] = fused_scores.get(chunk_id, 0.0) + _rrf_score(
            int(hit["rank"])
        )
    for chunk_id, rank in fts_ranks.items():
        fused_scores[chunk_id] = fused_scores.get(chunk_id, 0.0) + _rrf_score(rank)

    if not fused_scores:
        return []

    ordered_chunk_ids = sorted(
        fused_scores,
        key=lambda chunk_id: fused_scores[chunk_id],
        reverse=True,
    )
    results: list[dict[str, Any]] = []
    for chunk_id in ordered_chunk_ids:
        row = row_by_chunk_id.get(chunk_id)
        if row is None:
            continue

        from_vector = chunk_id in vector_hits
        from_fts = chunk_id in fts_scores
        retrieval_source = (
            "hybrid" if from_vector and from_fts else "qdrant_vector" if from_vector else "sqlite_fts"
        )
        text = str(row["text"])
        results.append(
            {
                "document_id": int(row["document_id"]),
                "chunk_id": chunk_id,
                "chunk_index": int(row["chunk_index"]),
                "score": round(fused_scores[chunk_id], 6),
                "fts_score": fts_scores.get(chunk_id),
                "vector_score": vector_hits.get(chunk_id, {}).get("score"),
                "retrieval_source": retrieval_source,
                "source_name": row["source_name"],
                "source_path": row["source_path"],
                "source_type": row["source_type"],
                "preview": _preview(text),
                "text": text if include_text else None,
            }
        )
        if len(results) >= limit:
            break

    return results


def _rrf_score(rank: int, *, rank_constant: int = 60) -> float:
    return 1.0 / (rank_constant + rank + 1)
