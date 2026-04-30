from __future__ import annotations

import json
from dataclasses import dataclass
from urllib import error, parse, request

from app.core.settings import Settings
from app.models.providers import ProviderStatus


PROVIDER_ALIASES = {
    "openrouter": "openrouter",
    "ollama": "ollama",
    "gemini": "gemini",
    "google": "gemini",
}


class ProviderError(Exception):
    def __init__(
        self,
        *,
        provider: str,
        code: str,
        message: str,
        status_code: int = 400,
        detail: str | None = None,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.code = code
        self.message = message
        self.status_code = status_code
        self.detail = detail

    def to_api_detail(self) -> dict[str, str | None]:
        return {
            "error": self.code,
            "provider": self.provider,
            "message": self.message,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class GenerationResult:
    provider: str
    model: str
    text: str


class BaseGenerationProvider:
    name: str
    aliases: tuple[str, ...] = ()

    def status(self) -> ProviderStatus:
        raise NotImplementedError

    def generate(self, prompt: str, model: str | None = None) -> GenerationResult:
        raise NotImplementedError


class OpenRouterProvider(BaseGenerationProvider):
    name = "openrouter"
    aliases = ("openrouter",)

    def __init__(self, *, api_key: str | None, model: str, base_url: str) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def status(self) -> ProviderStatus:
        configured = bool(self.api_key)
        return ProviderStatus(
            name=self.name,
            aliases=list(self.aliases),
            status="configured" if configured else "missing_credentials",
            configured=configured,
            model=self.model,
            base_url=self.base_url,
            detail=None
            if configured
            else "OPENROUTER_API_KEY is not set; generation is disabled.",
        )

    def generate(self, prompt: str, model: str | None = None) -> GenerationResult:
        if not self.api_key:
            raise ProviderError(
                provider=self.name,
                code="missing_credentials",
                message="OpenRouter generation requires OPENROUTER_API_KEY.",
                status_code=503,
            )

        selected_model = model or self.model
        payload = {
            "model": selected_model,
            "messages": [{"role": "user", "content": prompt}],
        }
        response_payload = _post_json(
            url=f"{self.base_url}/chat/completions",
            payload=payload,
            headers={"Authorization": f"Bearer {self.api_key}"},
            provider=self.name,
        )
        try:
            text = response_payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                provider=self.name,
                code="invalid_response",
                message="OpenRouter returned an unexpected response shape.",
                status_code=502,
                detail=exc.__class__.__name__,
            ) from exc

        return GenerationResult(provider=self.name, model=selected_model, text=text)


class OllamaProvider(BaseGenerationProvider):
    name = "ollama"
    aliases = ("ollama",)

    def __init__(self, *, base_url: str | None, model: str) -> None:
        self.base_url = base_url.rstrip("/") if base_url else None
        self.model = model

    def status(self) -> ProviderStatus:
        configured = bool(self.base_url and self.model)
        return ProviderStatus(
            name=self.name,
            aliases=list(self.aliases),
            status="configured" if configured else "disabled",
            configured=configured,
            model=self.model,
            base_url=self.base_url,
            detail=None
            if configured
            else "OLLAMA_BASE_URL and OLLAMA_MODEL are required for local generation.",
        )

    def generate(self, prompt: str, model: str | None = None) -> GenerationResult:
        if not self.base_url:
            raise ProviderError(
                provider=self.name,
                code="provider_disabled",
                message="Ollama generation requires OLLAMA_BASE_URL.",
                status_code=503,
            )

        selected_model = model or self.model
        response_payload = _post_json(
            url=f"{self.base_url}/api/generate",
            payload={"model": selected_model, "prompt": prompt, "stream": False},
            headers={},
            provider=self.name,
        )
        text = response_payload.get("response")
        if not isinstance(text, str):
            raise ProviderError(
                provider=self.name,
                code="invalid_response",
                message="Ollama returned an unexpected response shape.",
                status_code=502,
            )

        return GenerationResult(provider=self.name, model=selected_model, text=text)


class GeminiProvider(BaseGenerationProvider):
    name = "gemini"
    aliases = ("gemini", "google")

    def __init__(self, *, api_key: str | None, model: str) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    def status(self) -> ProviderStatus:
        configured = bool(self.api_key)
        return ProviderStatus(
            name=self.name,
            aliases=list(self.aliases),
            status="configured" if configured else "missing_credentials",
            configured=configured,
            model=self.model,
            base_url=self.base_url,
            detail=None
            if configured
            else "GEMINI_API_KEY is not set; generation is disabled.",
        )

    def generate(self, prompt: str, model: str | None = None) -> GenerationResult:
        if not self.api_key:
            raise ProviderError(
                provider=self.name,
                code="missing_credentials",
                message="Gemini generation requires GEMINI_API_KEY.",
                status_code=503,
            )

        selected_model = model or self.model
        query = parse.urlencode({"key": self.api_key})
        response_payload = _post_json(
            url=f"{self.base_url}/models/{selected_model}:generateContent?{query}",
            payload={"contents": [{"parts": [{"text": prompt}]}]},
            headers={},
            provider=self.name,
        )
        try:
            parts = response_payload["candidates"][0]["content"]["parts"]
            text = "".join(part.get("text", "") for part in parts)
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                provider=self.name,
                code="invalid_response",
                message="Gemini returned an unexpected response shape.",
                status_code=502,
                detail=exc.__class__.__name__,
            ) from exc

        return GenerationResult(provider=self.name, model=selected_model, text=text)


class ProviderFactory:
    def __init__(self, settings: Settings) -> None:
        self.default_provider = normalize_provider(settings.default_provider)
        self._providers: dict[str, BaseGenerationProvider] = {
            "openrouter": OpenRouterProvider(
                api_key=settings.openrouter_api_key,
                model=settings.openrouter_model,
                base_url=settings.openrouter_base_url,
            ),
            "ollama": OllamaProvider(
                base_url=settings.ollama_base_url,
                model=settings.ollama_model,
            ),
            "gemini": GeminiProvider(
                api_key=settings.gemini_api_key,
                model=settings.gemini_model,
            ),
        }

    def all_statuses(self) -> dict[str, ProviderStatus]:
        return {name: provider.status() for name, provider in self._providers.items()}

    def component_status(self) -> dict[str, object]:
        statuses = self.all_statuses()
        default_status = statuses.get(self.default_provider)
        configured_count = sum(1 for provider in statuses.values() if provider.configured)
        status_value = (
            "ok"
            if default_status and default_status.configured
            else "degraded"
            if configured_count
            else "disabled"
        )
        return {
            "status": status_value,
            "enabled": configured_count > 0,
            "optional": True,
            "detail": None
            if default_status and default_status.configured
            else f"Default provider '{self.default_provider}' is not configured.",
            "default_provider": self.default_provider,
            "available": configured_count,
            "providers": {
                name: status.model_dump(mode="json") for name, status in statuses.items()
            },
        }

    def generate(
        self, *, prompt: str, provider: str | None = None, model: str | None = None
    ) -> GenerationResult:
        provider_name = normalize_provider(provider or self.default_provider)
        selected_provider = self._providers.get(provider_name)
        if selected_provider is None:
            raise ProviderError(
                provider=provider_name,
                code="unknown_provider",
                message=f"Unknown provider '{provider_name}'.",
                status_code=404,
            )
        return selected_provider.generate(prompt=prompt, model=model)


def normalize_provider(provider: str) -> str:
    normalized = provider.strip().lower()
    return PROVIDER_ALIASES.get(normalized, normalized)


def _post_json(
    *,
    url: str,
    payload: dict[str, object],
    headers: dict[str, str],
    provider: str,
    timeout_seconds: float = 30.0,
) -> dict[str, object]:
    request_headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        **headers,
    }
    outbound_request = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=request_headers,
        method="POST",
    )

    try:
        with request.urlopen(outbound_request, timeout=timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        raise ProviderError(
            provider=provider,
            code="provider_http_error",
            message=f"{provider} returned HTTP {exc.code}.",
            status_code=502,
            detail=body,
        ) from exc
    except error.URLError as exc:
        raise ProviderError(
            provider=provider,
            code="provider_unavailable",
            message=f"{provider} is unavailable.",
            status_code=503,
            detail=str(exc.reason),
        ) from exc
    except json.JSONDecodeError as exc:
        raise ProviderError(
            provider=provider,
            code="invalid_response",
            message=f"{provider} returned non-JSON content.",
            status_code=502,
            detail=exc.__class__.__name__,
        ) from exc
