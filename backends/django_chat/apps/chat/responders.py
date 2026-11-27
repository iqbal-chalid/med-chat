import json
from abc import ABC, abstractmethod
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings


class AIProviderError(Exception):
    """Raised when an AI provider cannot generate a response."""


class BaseResponder(ABC):
    """Common interface for chat responders."""

    @abstractmethod
    def generate_response(self, messages: list[dict[str, str]]) -> str:
        """
        Generate a response from conversation messages.

        Messages use the OpenAI-compatible format:
        [{"role": "user", "content": "..."}]
        """
        raise NotImplementedError


class SimpleResponder(BaseResponder):
    """Fixed responder retained for development and testing."""

    def generate_response(self, messages: list[dict[str, str]]) -> str:
        return (
            "Thank you for your message. "
            "Your message has been received. "
            "The AI assistant is not yet connected."
        )


class GemmaResponder(BaseResponder):
    """Responder using the local LiteRT-LM OpenAI-compatible API."""

    def generate_response(self, messages: list[dict[str, str]]) -> str:
        api_url = settings.GEMMA_API_URL
        model = settings.GEMMA_MODEL
        timeout = settings.GEMMA_TIMEOUT

        request_messages = [
            {
                "role": "system",
                "content": settings.GEMMA_SYSTEM_PROMPT,
            },
            *messages,
        ]

        payload = {
            "model": model,
            "messages": request_messages,
        }

        request = Request(
            api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=timeout) as response:
                result = json.loads(response.read().decode("utf-8"))

        except HTTPError as exc:
            raise AIProviderError(f"AI provider returned HTTP {exc.code}.") from exc

        except (URLError, TimeoutError, OSError) as exc:
            raise AIProviderError("Could not connect to the AI provider.") from exc

        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise AIProviderError("AI provider returned an invalid response.") from exc

        try:
            content = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AIProviderError(
                "AI provider response has an unexpected format."
            ) from exc

        if not isinstance(content, str) or not content.strip():
            raise AIProviderError("AI provider returned an empty response.")

        return content.strip()


def get_responder() -> BaseResponder:
    """Return the responder configured in Django settings."""

    provider = getattr(settings, "AI_PROVIDER", "simple").lower()

    if provider == "gemma":
        return GemmaResponder()

    if provider == "simple":
        return SimpleResponder()

    raise ValueError(f"Unsupported AI provider: {provider}")
