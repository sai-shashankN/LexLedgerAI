from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any
from urllib import error, request


class QdrantUnavailableError(Exception):
    """Raised when optional Qdrant operations cannot be completed."""


class EmbeddingUnavailableError(QdrantUnavailableError):
    """Raised when optional vector embedding operations cannot be completed."""


class LocalHashingEmbedder:
    """Deterministic local embeddings for dependency-light demos.

    This is not a semantic model. It is a stable hashed lexical vector that lets
    the app exercise a real vector-store path without API keys or model downloads.
    """

    provider = "local_hashing"
    model = "local_hashing"

    def __init__(self, *, dim: int) -> None:
        if dim < 8:
            raise ValueError("EMBEDDING_DIM must be at least 8.")
        self.dim = dim

    def status(self) -> dict[str, object]:
        return {
            "status": "ok",
            "enabled": True,
            "optional": False,
            "embedding_provider": self.provider,
            "embedding_model": self.model,
            "embedding_dim": self.dim,
            "detail": (
                "local_hashing is a deterministic fallback/demo vectorizer; "
                "it is not semantic."
            ),
        }

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        for token in _embedding_tokens(text):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [round(value / norm, 8) for value in vector]


class OllamaEmbeddingClient:
    """Minimal Ollama /api/embed adapter for semantic local embeddings."""

    provider = "ollama"

    def __init__(
        self,
        *,
        base_url: str | None,
        model: str,
        dim: int,
        timeout_seconds: float,
    ) -> None:
        if dim < 1:
            raise ValueError("EMBEDDING_DIM must be at least 1.")
        self.base_url = base_url.rstrip("/") if base_url else None
        self.model = model
        self.dim = dim
        self.timeout_seconds = timeout_seconds

    def status(self) -> dict[str, object]:
        try:
            self.embed("LexLedgerAI embedding readiness check.")
        except EmbeddingUnavailableError as exc:
            return {
                "status": "unavailable",
                "enabled": True,
                "optional": True,
                "url": self.base_url,
                "embedding_provider": self.provider,
                "embedding_model": self.model,
                "embedding_dim": self.dim,
                "detail": str(exc),
            }

        return {
            "status": "ok",
            "enabled": True,
            "optional": True,
            "url": self.base_url,
            "embedding_provider": self.provider,
            "embedding_model": self.model,
            "embedding_dim": self.dim,
            "detail": "Ollama semantic embeddings are available.",
        }

    def embed(self, text: str) -> list[float]:
        if not self.base_url:
            raise EmbeddingUnavailableError(
                "OLLAMA_BASE_URL is not configured for EMBEDDING_PROVIDER=ollama."
            )

        payload = self._request_embed(text)
        vector = _extract_ollama_embedding(payload)
        if len(vector) != self.dim:
            raise EmbeddingUnavailableError(
                "Ollama embedding vector dimension "
                f"{len(vector)} does not match EMBEDDING_DIM={self.dim} for "
                f"model '{self.model}'. Set EMBEDDING_DIM to the model's actual "
                "dimension and ensure any existing Qdrant collection uses the same size."
            )
        return vector

    def _request_embed(self, text: str) -> dict[str, Any]:
        body = json.dumps({"model": self.model, "input": text}).encode("utf-8")
        embed_request = request.Request(
            f"{self.base_url}/api/embed",
            data=body,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(
                embed_request,
                timeout=self.timeout_seconds,
            ) as response:
                response_body = response.read().decode("utf-8")
                if response.status != 200:
                    raise EmbeddingUnavailableError(
                        f"HTTP {response.status} while requesting Ollama embeddings."
                    )
        except error.HTTPError as exc:
            raise EmbeddingUnavailableError(
                f"HTTP {exc.code} while requesting Ollama embeddings."
            ) from exc
        except error.URLError as exc:
            raise EmbeddingUnavailableError(
                f"Ollama embeddings unavailable: {exc.reason}"
            ) from exc
        except TimeoutError as exc:
            raise EmbeddingUnavailableError(
                "Ollama embeddings request timed out."
            ) from exc

        try:
            return json.loads(response_body)
        except json.JSONDecodeError as exc:
            raise EmbeddingUnavailableError(
                "Ollama embeddings API returned invalid JSON."
            ) from exc


class QdrantStatusProbe:
    """Small readiness probe that keeps Qdrant optional."""

    def __init__(
        self,
        *,
        url: str | None,
        api_key: str | None,
        enabled: bool,
        timeout_seconds: float,
    ) -> None:
        self.url = url.rstrip("/") if url else None
        self.api_key = api_key
        self.enabled = enabled and bool(self.url)
        self.timeout_seconds = timeout_seconds

    def check(self) -> dict[str, object]:
        if not self.enabled:
            return {
                "status": "disabled",
                "enabled": False,
                "optional": True,
                "url": self.url,
                "collections_count": None,
                "detail": "Qdrant integration is not configured for this runtime.",
            }

        try:
            payload = self.request_json("GET", "/collections")
        except QdrantUnavailableError as exc:
            return {
                "status": "unavailable",
                "enabled": True,
                "optional": True,
                "url": self.url,
                "collections_count": None,
                "detail": str(exc),
            }

        collections = payload.get("result", {}).get("collections", [])
        return {
            "status": "ok",
            "enabled": True,
            "optional": True,
            "url": self.url,
            "collections_count": len(collections),
            "detail": None,
        }

    def request_json(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        accepted_statuses: set[int] | None = None,
    ) -> dict[str, Any]:
        if not self.enabled or not self.url:
            raise QdrantUnavailableError("Qdrant is disabled or missing QDRANT_URL.")

        accepted = accepted_statuses or {200}
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if self.api_key:
            headers["api-key"] = self.api_key

        qdrant_request = request.Request(
            f"{self.url}{path}",
            data=body,
            headers=headers,
            method=method,
        )

        try:
            with request.urlopen(
                qdrant_request,
                timeout=self.timeout_seconds,
            ) as response:
                response_body = response.read().decode("utf-8")
                if response.status not in accepted:
                    raise QdrantUnavailableError(
                        f"HTTP {response.status} while contacting Qdrant."
                    )
        except error.HTTPError as exc:
            if exc.code in accepted:
                return {}
            raise QdrantUnavailableError(
                f"HTTP {exc.code} while contacting Qdrant."
            ) from exc
        except error.URLError as exc:
            raise QdrantUnavailableError(f"Connection failed: {exc.reason}") from exc
        except TimeoutError as exc:
            raise QdrantUnavailableError("Connection timed out.") from exc

        if not response_body:
            return {}
        try:
            return json.loads(response_body)
        except json.JSONDecodeError as exc:
            raise QdrantUnavailableError("Qdrant returned invalid JSON.") from exc


class OptionalQdrantRetrievalAdapter:
    """Optional Qdrant vector index with safe SQLite fallback semantics."""

    def __init__(
        self,
        probe: QdrantStatusProbe,
        *,
        collection_name: str,
        embedding_provider: str,
        embedding_model: str,
        embedding_dim: int,
        ollama_base_url: str | None,
    ) -> None:
        self.probe = probe
        self.collection_name = collection_name
        self.embedding_provider = embedding_provider.strip().lower()
        self.embedding_dim = embedding_dim
        self.embedder = _build_embedder(
            embedding_provider=self.embedding_provider,
            embedding_model=embedding_model,
            embedding_dim=embedding_dim,
            ollama_base_url=ollama_base_url,
            timeout_seconds=probe.timeout_seconds,
        )
        self.embedding_model = (
            self.embedder.model if self.embedder is not None else embedding_model
        )

    def embedding_status(self) -> dict[str, object]:
        if self.embedder is None:
            return {
                "status": "error",
                "enabled": True,
                "optional": True,
                "embedding_provider": self.embedding_provider,
                "embedding_model": self.embedding_model,
                "embedding_dim": self.embedding_dim,
                "detail": (
                    "Unsupported EMBEDDING_PROVIDER. Use 'ollama' for semantic "
                    "embeddings or 'local_hashing' for fallback/demo mode."
                ),
            }
        return self.embedder.status()

    def status(self) -> dict[str, object]:
        probe_status = self.probe.check()
        if probe_status["status"] != "ok":
            return {
                **probe_status,
                "collection": self.collection_name,
                "embedding_provider": self.embedding_provider,
                "embedding_model": self.embedding_model,
                "embedding_dim": self.embedding_dim,
                "vector_search_available": False,
            }

        embedding_status = self.embedding_status()
        if self.embedder is None:
            return {
                **probe_status,
                "status": "error",
                "collection": self.collection_name,
                "embedding_provider": self.embedding_provider,
                "embedding_model": self.embedding_model,
                "embedding_dim": self.embedding_dim,
                "vector_search_available": False,
                "detail": embedding_status["detail"],
            }

        if embedding_status["status"] != "ok":
            return {
                **probe_status,
                "status": "unavailable",
                "collection": self.collection_name,
                "embedding_provider": self.embedding_provider,
                "embedding_model": self.embedding_model,
                "embedding_dim": self.embedding_dim,
                "vector_search_available": False,
                "detail": embedding_status["detail"],
            }

        try:
            self.ensure_collection()
        except QdrantUnavailableError as exc:
            return {
                **probe_status,
                "status": "unavailable",
                "collection": self.collection_name,
                "embedding_provider": self.embedding_provider,
                "embedding_model": self.embedding_model,
                "embedding_dim": self.embedding_dim,
                "vector_search_available": False,
                "detail": str(exc),
            }

        return {
            **probe_status,
            "collection": self.collection_name,
            "embedding_provider": self.embedding_provider,
            "embedding_model": self.embedding_model,
            "embedding_dim": self.embedding_dim,
            "vector_search_available": True,
            "detail": _vector_search_detail(self.embedding_provider),
        }

    def ensure_collection(self) -> None:
        collection_path = f"/collections/{self.collection_name}"
        try:
            payload = self.probe.request_json("GET", collection_path)
        except QdrantUnavailableError as exc:
            if "HTTP 404" not in str(exc):
                raise
            self.probe.request_json(
                "PUT",
                collection_path,
                payload={
                    "vectors": {
                        "size": self.embedding_dim,
                        "distance": "Cosine",
                    }
                },
                accepted_statuses={200},
            )
            return

        vector_size = _extract_vector_size(payload)
        if vector_size is not None and vector_size != self.embedding_dim:
            raise QdrantUnavailableError(
                "Qdrant collection vector size "
                f"{vector_size} does not match EMBEDDING_DIM={self.embedding_dim}. "
                "Use a matching embedding model/dimension or recreate the collection."
            )

    def delete_by_source_path(self, source_path: str | None) -> dict[str, object]:
        if not source_path:
            return {"status": "skipped", "detail": "No source_path provided."}

        status = self.status()
        if not status.get("vector_search_available"):
            return status

        try:
            self.probe.request_json(
                "POST",
                f"/collections/{self.collection_name}/points/delete?wait=true",
                payload={
                    "filter": {
                        "must": [
                            {"key": "source_path", "match": {"value": source_path}}
                        ]
                    }
                },
            )
        except QdrantUnavailableError as exc:
            return {
                **status,
                "status": "unavailable",
                "vector_search_available": False,
                "detail": str(exc),
            }
        return status

    def upsert_chunks(
        self,
        *,
        chunks: list[dict[str, Any]],
        source_name: str,
        source_path: str | None,
        source_type: str,
    ) -> dict[str, object]:
        status = self.status()
        if not status.get("vector_search_available"):
            return status

        try:
            points: list[dict[str, Any]] = []
            for chunk in chunks:
                chunk_id = int(chunk["id"])
                document_id = int(chunk["document_id"])
                points.append(
                    {
                        "id": chunk_id,
                        "vector": self.embedder.embed(str(chunk["text"])),
                        "payload": {
                            "document_id": document_id,
                            "chunk_id": chunk_id,
                            "source_name": source_name,
                            "chunk_index": int(chunk["chunk_index"]),
                            "source_path": source_path,
                            "source_type": source_type,
                        },
                    }
                )
        except QdrantUnavailableError as exc:
            return {
                **status,
                "status": "unavailable",
                "vector_search_available": False,
                "detail": str(exc),
            }

        if not points:
            return {**status, "detail": "No chunks to upsert."}

        try:
            self.probe.request_json(
                "PUT",
                f"/collections/{self.collection_name}/points?wait=true",
                payload={"points": points},
            )
        except QdrantUnavailableError as exc:
            return {
                **status,
                "status": "unavailable",
                "vector_search_available": False,
                "detail": str(exc),
            }

        return {
            **status,
            "upserted_points": len(points),
            "detail": f"Upserted {len(points)} Qdrant vector points.",
        }

    def search(self, query: str, *, limit: int) -> dict[str, object]:
        status = self.status()
        if not query.strip() or limit < 1:
            return {**status, "results": []}
        if not status.get("vector_search_available"):
            return {**status, "results": []}

        try:
            payload = self.probe.request_json(
                "POST",
                f"/collections/{self.collection_name}/points/search",
                payload={
                    "vector": self.embedder.embed(query),
                    "limit": limit,
                    "with_payload": True,
                    "with_vector": False,
                },
            )
        except QdrantUnavailableError as exc:
            return {
                **status,
                "status": "unavailable",
                "vector_search_available": False,
                "detail": str(exc),
                "results": [],
            }

        return {
            **status,
            "results": [
                {
                    "point_id": hit.get("id"),
                    "score": float(hit.get("score") or 0.0),
                    "payload": hit.get("payload") or {},
                }
                for hit in payload.get("result", [])
            ],
        }


def _embedding_tokens(text: str) -> list[str]:
    words = re.findall(r"[\w]+", text.lower())
    char_trigrams = [
        compact[index : index + 3]
        for compact in (re.sub(r"\s+", " ", text.lower()).strip(),)
        for index in range(max(0, len(compact) - 2))
    ]
    return words + char_trigrams[:400]


def _build_embedder(
    *,
    embedding_provider: str,
    embedding_model: str,
    embedding_dim: int,
    ollama_base_url: str | None,
    timeout_seconds: float,
) -> LocalHashingEmbedder | OllamaEmbeddingClient | None:
    if embedding_provider == LocalHashingEmbedder.provider:
        return LocalHashingEmbedder(dim=embedding_dim)
    if embedding_provider == OllamaEmbeddingClient.provider:
        return OllamaEmbeddingClient(
            base_url=ollama_base_url,
            model=embedding_model,
            dim=embedding_dim,
            timeout_seconds=timeout_seconds,
        )
    return None


def _extract_ollama_embedding(payload: dict[str, Any]) -> list[float]:
    embeddings = payload.get("embeddings")
    if isinstance(embeddings, list) and embeddings:
        first_embedding = embeddings[0]
        if isinstance(first_embedding, list):
            return _coerce_embedding_vector(first_embedding)
        return _coerce_embedding_vector(embeddings)

    embedding = payload.get("embedding")
    if isinstance(embedding, list):
        return _coerce_embedding_vector(embedding)

    raise EmbeddingUnavailableError(
        "Ollama embeddings API response did not include 'embeddings' or 'embedding'."
    )


def _coerce_embedding_vector(raw_values: list[Any]) -> list[float]:
    try:
        vector = [float(value) for value in raw_values]
    except (TypeError, ValueError) as exc:
        raise EmbeddingUnavailableError(
            "Ollama embeddings API returned a non-numeric vector."
        ) from exc
    if not vector:
        raise EmbeddingUnavailableError("Ollama embeddings API returned an empty vector.")
    return vector


def _vector_search_detail(embedding_provider: str) -> str:
    if embedding_provider == OllamaEmbeddingClient.provider:
        return "Qdrant vector retrieval is available with Ollama semantic embeddings."
    return (
        "Qdrant vector retrieval is available with local_hashing fallback vectors; "
        "local_hashing is not semantic."
    )


def _extract_vector_size(payload: dict[str, Any]) -> int | None:
    vectors = (
        payload.get("result", {})
        .get("config", {})
        .get("params", {})
        .get("vectors")
    )
    if isinstance(vectors, dict) and isinstance(vectors.get("size"), int):
        return int(vectors["size"])
    return None
