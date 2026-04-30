from __future__ import annotations

import re
from dataclasses import dataclass, field
from time import perf_counter
from typing import Any, Callable

from app.models.chat import (
    ChatCitation,
    ChatRequest,
    ChatResponse,
    ChatVerifierMetadata,
    ChatWorkflowTraceStep,
)
from app.services.documents import RetrievalService
from app.services.providers import ProviderError, ProviderFactory


EXTRACTIVE_PROVIDER = "extractive"
EXTRACTIVE_MODEL = "extractive-citations-v1"
MAX_CONTEXT_CHARS = 4500
STOPWORDS = {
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
    "note",
    "says",
    "say",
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


@dataclass
class AgentState:
    request: ChatRequest
    plan: dict[str, object] = field(default_factory=dict)
    retrieved_chunks: list[dict[str, Any]] = field(default_factory=list)
    citations: list[ChatCitation] = field(default_factory=list)
    answer: str = ""
    provider: str = EXTRACTIVE_PROVIDER
    model: str = EXTRACTIVE_MODEL
    verifier: ChatVerifierMetadata | None = None
    confidence: float = 0.0
    warnings: list[str] = field(default_factory=list)
    trace: list[ChatWorkflowTraceStep] = field(default_factory=list)


class AgenticChatService:
    """Small in-code graph for planner -> retriever -> reasoner -> verifier."""

    def __init__(
        self,
        *,
        retrieval_service: RetrievalService,
        provider_factory: ProviderFactory,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.provider_factory = provider_factory

    def run(self, chat_request: ChatRequest) -> ChatResponse:
        state = AgentState(request=chat_request)
        self._run_node(state, "planner", self._planner_node)
        self._run_node(state, "retriever", self._retriever_node)
        self._run_node(state, "reasoner", self._reasoner_node)
        self._run_node(state, "verifier", self._verifier_node)

        return ChatResponse(
            answer=state.answer,
            citations=state.citations,
            confidence=state.confidence,
            provider=state.provider,
            model=state.model,
            workflow_trace=state.trace if chat_request.include_trace else _compact_trace(state.trace),
            verifier=state.verifier
            or ChatVerifierMetadata(
                citations_present=False,
                answer_supported_by_retrieved_evidence=False,
                warnings=["Verifier did not run."],
            ),
            retrieval_count=len(state.retrieved_chunks),
        )

    def _run_node(
        self,
        state: AgentState,
        node_name: str,
        node: Callable[[AgentState], dict[str, object]],
    ) -> None:
        started = perf_counter()
        status = "ok"
        details: dict[str, object] = {}
        try:
            details = node(state)
        except Exception:
            status = "error"
            raise
        finally:
            state.trace.append(
                ChatWorkflowTraceStep(
                    node=node_name,
                    status=status,
                    duration_ms=round((perf_counter() - started) * 1000, 2),
                    details=details,
                )
            )

    def _planner_node(self, state: AgentState) -> dict[str, object]:
        terms = _query_terms(state.request.query)
        retrieval_query = " ".join(terms[:8]) or state.request.query
        state.plan = {
            "strategy": "retrieve_then_answer_with_citations",
            "query_terms": terms[:8],
            "retrieval_query": retrieval_query,
            "limit": state.request.limit,
            "provider_requested": _explicit_provider_requested(state.request),
            "provider_auto_enabled": self._should_try_configured_default(state.request),
        }
        return {
            "strategy": state.plan["strategy"],
            "query_term_count": len(terms),
            "limit": state.request.limit,
            "provider_requested": state.plan["provider_requested"],
            "provider_auto_enabled": state.plan["provider_auto_enabled"],
        }

    def _retriever_node(self, state: AgentState) -> dict[str, object]:
        retrieval = self.retrieval_service.search(
            query=str(state.plan.get("retrieval_query") or state.request.query),
            limit=state.request.limit,
            include_text=True,
        )
        state.retrieved_chunks = list(retrieval["results"])
        state.citations = [
            _citation_from_chunk(citation_id=index + 1, chunk=chunk)
            for index, chunk in enumerate(state.retrieved_chunks)
        ]
        return {
            "retrieval_mode": retrieval["retrieval_mode"],
            "qdrant_status": retrieval["qdrant_status"],
            "retrieval_count": len(state.retrieved_chunks),
            "citation_count": len(state.citations),
        }

    def _reasoner_node(self, state: AgentState) -> dict[str, object]:
        if not state.retrieved_chunks:
            state.answer = (
                "I could not find source-backed evidence for this question in the "
                "indexed workspace. Add or sync relevant documents, then try again."
            )
            state.warnings.append("No retrieved chunks were available for citation-backed answering.")
            return {
                "mode": "no_evidence",
                "provider": state.provider,
                "model": state.model,
                "warning_count": len(state.warnings),
            }

        if _explicit_provider_requested(state.request) or bool(
            state.plan.get("provider_auto_enabled")
        ):
            provider_result = self._try_provider_generation(state)
            if provider_result is not None:
                return provider_result

        state.answer = _build_extractive_answer(
            query=state.request.query,
            chunks=state.retrieved_chunks,
        )
        state.provider = EXTRACTIVE_PROVIDER
        state.model = EXTRACTIVE_MODEL
        return {
            "mode": "extractive_fallback",
            "provider": state.provider,
            "model": state.model,
            "warning_count": len(state.warnings),
        }

    def _should_try_configured_default(self, request: ChatRequest) -> bool:
        if _explicit_provider_requested(request):
            return False

        default_provider = self.provider_factory.default_provider
        default_status = self.provider_factory.all_statuses().get(default_provider)
        if default_status is None or not default_status.configured:
            return False

        # Local Ollama can be "configured" by URL but unavailable; keep it opt-in.
        return default_provider != "ollama"

    def _try_provider_generation(self, state: AgentState) -> dict[str, object] | None:
        prompt = _build_provider_prompt(
            query=state.request.query,
            citations=state.citations,
            chunks=state.retrieved_chunks,
        )
        try:
            generation = self.provider_factory.generate(
                prompt=prompt,
                provider=state.request.provider,
                model=state.request.model,
            )
        except ProviderError as exc:
            state.warnings.append(
                f"Provider generation fell back to extractive mode: {exc.code}."
            )
            return None

        state.provider = generation.provider
        state.model = generation.model
        if not generation.text.strip():
            state.warnings.append("Provider generation returned empty text; using extractive fallback.")
            return None

        state.answer = _ensure_citation_markers(generation.text, state.citations)
        return {
            "mode": "provider_generation",
            "provider": state.provider,
            "model": state.model,
            "citation_markers_present": _has_citation_markers(generation.text),
            "warning_count": len(state.warnings),
        }

    def _verifier_node(self, state: AgentState) -> dict[str, object]:
        marker_ids = _extract_citation_marker_ids(state.answer)
        citations_by_id = {
            citation.citation_id: citation for citation in state.citations
        }
        retrieved_chunk_ids = {int(chunk["chunk_id"]) for chunk in state.retrieved_chunks}
        invalid_marker_ids = [
            marker_id for marker_id in marker_ids if marker_id not in citations_by_id
        ]
        markers_without_retrieved_chunks = [
            marker_id
            for marker_id in marker_ids
            if marker_id in citations_by_id
            and citations_by_id[marker_id].chunk_id not in retrieved_chunk_ids
        ]
        cited_chunk_ids = [
            citations_by_id[marker_id].chunk_id
            for marker_id in marker_ids
            if marker_id in citations_by_id
            and citations_by_id[marker_id].chunk_id in retrieved_chunk_ids
        ]
        citations_present = bool(state.citations and marker_ids)
        citations_from_retrieval = bool(cited_chunk_ids) and not markers_without_retrieved_chunks
        supported = bool(
            citations_present
            and not invalid_marker_ids
            and citations_from_retrieval
        )

        warnings = list(state.warnings)
        if not state.retrieved_chunks:
            warnings.append("No retrieved evidence was available.")
        if not citations_present:
            warnings.append("Answer does not contain source citation markers.")
        if invalid_marker_ids:
            markers = ", ".join(f"[{marker_id}]" for marker_id in invalid_marker_ids)
            warnings.append(f"Answer contains invalid citation markers: {markers}.")
        if markers_without_retrieved_chunks:
            markers = ", ".join(
                f"[{marker_id}]" for marker_id in markers_without_retrieved_chunks
            )
            warnings.append(
                "Answer contains citation markers not tied to retrieved chunks: "
                f"{markers}."
            )
        if state.provider == EXTRACTIVE_PROVIDER:
            warnings.append("Answer used conservative extractive fallback generation.")

        state.verifier = ChatVerifierMetadata(
            citations_present=citations_present,
            answer_supported_by_retrieved_evidence=supported,
            cited_chunk_ids=cited_chunk_ids,
            warnings=warnings,
        )
        state.confidence = _calculate_confidence(
            retrieval_count=len(state.retrieved_chunks),
            citation_count=len(state.citations),
            supported=supported,
            provider_used=state.provider != EXTRACTIVE_PROVIDER,
            warning_count=len(warnings),
        )
        return {
            "citations_present": citations_present,
            "answer_supported_by_retrieved_evidence": supported,
            "warning_count": len(warnings),
            "confidence": state.confidence,
        }


def _citation_from_chunk(*, citation_id: int, chunk: dict[str, Any]) -> ChatCitation:
    text = str(chunk.get("text") or chunk.get("preview") or "")
    return ChatCitation(
        citation_id=citation_id,
        document_id=int(chunk["document_id"]),
        chunk_id=int(chunk["chunk_id"]),
        chunk_index=int(chunk["chunk_index"]),
        source_name=str(chunk["source_name"]),
        source_path=chunk.get("source_path"),
        source_type=str(chunk["source_type"]),
        score=float(chunk["score"]),
        excerpt=_clean_excerpt(text),
    )


def _build_provider_prompt(
    *,
    query: str,
    citations: list[ChatCitation],
    chunks: list[dict[str, Any]],
) -> str:
    context_parts: list[str] = []
    remaining_chars = MAX_CONTEXT_CHARS
    for citation, chunk in zip(citations, chunks, strict=False):
        text = _compact_text(str(chunk.get("text") or chunk.get("preview") or ""))
        if not text:
            continue
        snippet = f"[{citation.citation_id}] {citation.source_name} chunk {citation.chunk_index}: {text}"
        if len(snippet) > remaining_chars:
            snippet = snippet[:remaining_chars].rstrip()
        context_parts.append(snippet)
        remaining_chars -= len(snippet)
        if remaining_chars <= 0:
            break

    context = "\n\n".join(context_parts)
    return (
        "You are LexLedgerAI. Answer only from the retrieved evidence below. "
        "Use bracket citations like [1] and [2] for every factual claim. "
        "If the evidence is insufficient, say so.\n\n"
        f"Question:\n{query}\n\n"
        f"Retrieved evidence:\n{context}\n\n"
        "Answer:"
    )


def _build_extractive_answer(*, query: str, chunks: list[dict[str, Any]]) -> str:
    terms = set(_query_terms(query))
    sentences: list[str] = []
    for index, chunk in enumerate(chunks[:3], start=1):
        text = str(chunk.get("text") or chunk.get("preview") or "")
        sentence = _best_sentence(text=text, query_terms=terms)
        if sentence:
            sentences.append(f"{sentence} [{index}]")

    if not sentences:
        return (
            "The retrieved documents contain potentially relevant material, but no concise "
            "extractive sentence could be selected. Review the cited chunks. [1]"
        )

    return " ".join(sentences)


def _best_sentence(*, text: str, query_terms: set[str]) -> str:
    candidates = [
        _compact_text(part)
        for part in re.split(r"(?<=[.!?])\s+|\n+", text)
        if _compact_text(part)
    ]
    if not candidates:
        return _clean_excerpt(text, max_chars=320)

    def score(sentence: str) -> tuple[int, int]:
        sentence_terms = set(_query_terms(sentence))
        return (len(sentence_terms & query_terms), -len(sentence))

    best = max(candidates, key=score)
    return _clean_excerpt(best, max_chars=320)


def _ensure_citation_markers(answer: str, citations: list[ChatCitation]) -> str:
    cleaned = answer.strip()
    if not cleaned:
        return _build_extractive_answer(query="", chunks=[])
    if _has_citation_markers(cleaned):
        return cleaned
    marker_text = ", ".join(f"[{citation.citation_id}]" for citation in citations[:3])
    return f"{cleaned}\n\nSources: {marker_text}"


def _calculate_confidence(
    *,
    retrieval_count: int,
    citation_count: int,
    supported: bool,
    provider_used: bool,
    warning_count: int,
) -> float:
    if retrieval_count == 0 or citation_count == 0:
        return 0.0

    confidence = 0.35
    confidence += min(citation_count, 4) * 0.08
    if supported:
        confidence += 0.22
    if provider_used:
        confidence += 0.05
    confidence -= min(warning_count, 4) * 0.04
    return round(max(0.0, min(confidence, 0.85)), 2)


def _compact_trace(trace: list[ChatWorkflowTraceStep]) -> list[ChatWorkflowTraceStep]:
    return [
        ChatWorkflowTraceStep(
            node=step.node,
            status=step.status,
            duration_ms=step.duration_ms,
            details={},
        )
        for step in trace
    ]


def _query_terms(text: str) -> list[str]:
    return [
        term
        for term in re.findall(r"[\w]+", text.lower())
        if len(term) > 2 and term not in STOPWORDS
    ]


def _explicit_provider_requested(request: ChatRequest) -> bool:
    return bool(request.provider or request.model)


def _has_citation_markers(text: str) -> bool:
    return bool(re.search(r"\[\d+\]", text))


def _extract_citation_marker_ids(text: str) -> list[int]:
    marker_ids: list[int] = []
    seen: set[int] = set()
    for match in re.finditer(r"\[(\d+)\]", text):
        marker_id = int(match.group(1))
        if marker_id not in seen:
            marker_ids.append(marker_id)
            seen.add(marker_id)
    return marker_ids


def _clean_excerpt(text: str, *, max_chars: int = 240) -> str:
    compact = _compact_text(text)
    if len(compact) <= max_chars:
        return compact
    return f"{compact[: max_chars - 1].rstrip()}..."


def _compact_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()
