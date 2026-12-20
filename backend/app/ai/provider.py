from collections.abc import Mapping
import json
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.errors import ApiError
from app.core.settings import Settings

MAX_PROVIDER_RESPONSE_BYTES = 256 * 1024


class StructuredAssistantProvider(Protocol):
    @property
    def label(self) -> str: ...

    def generate(self, *, system_prompt: str, user_context: Mapping[str, Any]) -> Any: ...


class OpenAICompatibleProvider:
    """Adapter for providers exposing the OpenAI-compatible chat completions format."""

    def __init__(self, settings: Settings) -> None:
        if not settings.ai_is_configured:
            raise ApiError(503, "ai_not_configured", "AI assistance is not configured.")
        self._settings = settings

    @property
    def label(self) -> str:
        return "Configured AI provider"

    def generate(self, *, system_prompt: str, user_context: Mapping[str, Any]) -> Any:
        endpoint = f"{self._settings.ai_api_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": self._settings.ai_model,
            "temperature": 0.2,
            "max_tokens": 1100,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_context, ensure_ascii=False)},
            ],
        }
        request = Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._settings.ai_api_key.get_secret_value()}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self._settings.ai_request_timeout_seconds) as response:
                raw_response = response.read(MAX_PROVIDER_RESPONSE_BYTES + 1)
        except HTTPError as error:
            error.close()
            raise ApiError(502, "ai_provider_error", "The configured AI provider could not complete the request.") from None
        except (URLError, TimeoutError, OSError):
            raise ApiError(502, "ai_provider_unavailable", "The configured AI provider is unavailable.") from None

        if len(raw_response) > MAX_PROVIDER_RESPONSE_BYTES:
            raise ApiError(502, "ai_response_too_large", "The AI provider returned an unsupported response.")
        try:
            envelope = json.loads(raw_response)
            content = envelope["choices"][0]["message"]["content"]
            result = json.loads(content)
        except (json.JSONDecodeError, KeyError, IndexError, TypeError):
            raise ApiError(502, "ai_invalid_response", "The AI provider returned an unsupported response.") from None
        if not isinstance(result, dict):
            raise ApiError(502, "ai_invalid_response", "The AI provider returned an unsupported response.")
        return result
