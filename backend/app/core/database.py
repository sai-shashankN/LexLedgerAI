from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "2"


class SQLiteMetadataStore:
    """Bootstrap and health-check the local SQLite metadata database."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def initialize(self) -> dict[str, object]:
        self.path.parent.mkdir(parents=True, exist_ok=True)

        with closing(sqlite3.connect(self.path)) as connection:
            connection.execute("PRAGMA journal_mode=WAL;")
            connection.execute("PRAGMA foreign_keys=ON;")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    description TEXT NOT NULL,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS runtime_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_type TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    source_path TEXT,
                    mime_type TEXT,
                    content_sha256 TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_documents_source_path
                ON documents(source_path)
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    char_start INTEGER NOT NULL,
                    char_end INTEGER NOT NULL,
                    token_estimate INTEGER NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE,
                    UNIQUE(document_id, chunk_index)
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_chunks_document_id
                ON chunks(document_id)
                """
            )
            connection.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts
                USING fts5(
                    chunk_id UNINDEXED,
                    document_id UNINDEXED,
                    text,
                    tokenize = 'unicode61'
                )
                """
            )
            connection.execute(
                """
                INSERT OR IGNORE INTO schema_migrations (version, description)
                VALUES (?, ?)
                """,
                ("1", "Phase 2 runtime bootstrap"),
            )
            connection.execute(
                """
                INSERT OR IGNORE INTO schema_migrations (version, description)
                VALUES (?, ?)
                """,
                (SCHEMA_VERSION, "Phase 4 document ingestion and FTS retrieval"),
            )
            connection.execute(
                """
                INSERT INTO runtime_metadata (key, value, updated_at)
                VALUES ('schema_version', ?, CURRENT_TIMESTAMP)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (SCHEMA_VERSION,),
            )
            connection.commit()

        return self.health_check()

    def health_check(self) -> dict[str, object]:
        try:
            with closing(sqlite3.connect(self.path)) as connection:
                cursor = connection.execute(
                    "SELECT value FROM runtime_metadata WHERE key = 'schema_version'"
                )
                row = cursor.fetchone()

            return {
                "status": "ok",
                "enabled": True,
                "optional": False,
                "path": str(self.path),
                "schema_version": row[0] if row else SCHEMA_VERSION,
                "detail": None,
            }
        except sqlite3.Error as exc:
            return {
                "status": "error",
                "enabled": True,
                "optional": False,
                "path": str(self.path),
                "schema_version": None,
                "detail": str(exc),
            }

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON;")
        return connection

    def insert_document_with_chunks(
        self,
        *,
        source_type: str,
        source_name: str,
        source_path: str | None,
        mime_type: str | None,
        content_sha256: str,
        size_bytes: int,
        chunks: list[dict[str, Any]],
        replace_source_path: bool = False,
    ) -> dict[str, Any]:
        with closing(self.connect()) as connection:
            if replace_source_path and source_path:
                existing_rows = connection.execute(
                    "SELECT id FROM documents WHERE source_path = ?",
                    (source_path,),
                ).fetchall()
                if existing_rows:
                    document_ids = [row["id"] for row in existing_rows]
                    placeholders = ", ".join("?" for _ in document_ids)
                    connection.execute(
                        f"DELETE FROM chunks_fts WHERE document_id IN ({placeholders})",
                        document_ids,
                    )
                    connection.execute(
                        f"DELETE FROM documents WHERE id IN ({placeholders})",
                        document_ids,
                    )

            cursor = connection.execute(
                """
                INSERT INTO documents (
                    source_type,
                    source_name,
                    source_path,
                    mime_type,
                    content_sha256,
                    size_bytes,
                    chunk_count
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source_type,
                    source_name,
                    source_path,
                    mime_type,
                    content_sha256,
                    size_bytes,
                    len(chunks),
                ),
            )
            document_id = int(cursor.lastrowid)

            inserted_chunks: list[dict[str, Any]] = []
            for chunk in chunks:
                chunk_cursor = connection.execute(
                    """
                    INSERT INTO chunks (
                        document_id,
                        chunk_index,
                        text,
                        char_start,
                        char_end,
                        token_estimate,
                        metadata_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        document_id,
                        chunk["chunk_index"],
                        chunk["text"],
                        chunk["char_start"],
                        chunk["char_end"],
                        chunk["token_estimate"],
                        chunk["metadata_json"],
                    ),
                )
                chunk_id = int(chunk_cursor.lastrowid)
                connection.execute(
                    """
                    INSERT INTO chunks_fts (chunk_id, document_id, text)
                    VALUES (?, ?, ?)
                    """,
                    (chunk_id, document_id, chunk["text"]),
                )
                inserted_chunks.append(
                    {
                        "id": chunk_id,
                        "document_id": document_id,
                        **chunk,
                    }
                )

            connection.commit()

        return {
            "document_id": document_id,
            "chunk_count": len(inserted_chunks),
            "chunks": inserted_chunks,
        }

    def list_documents(self, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        with closing(self.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    source_type,
                    source_name,
                    source_path,
                    mime_type,
                    content_sha256,
                    size_bytes,
                    chunk_count,
                    created_at,
                    updated_at
                FROM documents
                ORDER BY updated_at DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        return [dict(row) for row in rows]

    def search_chunks(self, *, fts_query: str, limit: int = 8) -> list[dict[str, Any]]:
        with closing(self.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    chunks.id AS chunk_id,
                    chunks.document_id,
                    chunks.chunk_index,
                    chunks.text,
                    chunks.char_start,
                    chunks.char_end,
                    documents.source_name,
                    documents.source_path,
                    documents.source_type,
                    bm25(chunks_fts) AS rank
                FROM chunks_fts
                JOIN chunks ON chunks.id = chunks_fts.chunk_id
                JOIN documents ON documents.id = chunks.document_id
                WHERE chunks_fts MATCH ?
                ORDER BY rank ASC
                LIMIT ?
                """,
                (fts_query, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def hydrate_chunks_by_ids(self, chunk_ids: list[int]) -> dict[int, dict[str, Any]]:
        if not chunk_ids:
            return {}

        unique_chunk_ids = list(dict.fromkeys(int(chunk_id) for chunk_id in chunk_ids))
        placeholders = ", ".join("?" for _ in unique_chunk_ids)
        with closing(self.connect()) as connection:
            rows = connection.execute(
                f"""
                SELECT
                    chunks.id AS chunk_id,
                    chunks.document_id,
                    chunks.chunk_index,
                    chunks.text,
                    chunks.char_start,
                    chunks.char_end,
                    documents.source_name,
                    documents.source_path,
                    documents.source_type
                FROM chunks
                JOIN documents ON documents.id = chunks.document_id
                WHERE chunks.id IN ({placeholders})
                """,
                unique_chunk_ids,
            ).fetchall()

        return {int(row["chunk_id"]): dict(row) for row in rows}
