"""AI-powered text polisher — cleans up raw transcription output."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError

from voice_typer.config import AiPolishConfig

logger = logging.getLogger(__name__)

_POLISH_TIMEOUT_SECONDS = 15


class _LlmProvider(ABC):
    """Abstract LLM backend."""

    @abstractmethod
    def complete(self, system_prompt: str, user_text: str) -> str: ...


class _GeminiProvider(_LlmProvider):
    def __init__(self, api_key: str, model: str) -> None:
        try:
            from google import genai  # type: ignore[import-untyped]
        except ImportError as exc:
            raise RuntimeError(
                "google-genai SDK not installed. Run: uv pip install -e '.[ai]'"
            ) from exc

        self._client = genai.Client(api_key=api_key or None)
        self._model = model

    def complete(self, system_prompt: str, user_text: str) -> str:
        from google.genai import types  # type: ignore[import-untyped]

        response = self._client.models.generate_content(
            model=self._model,
            contents=user_text,
            config=types.GenerateContentConfig(system_instruction=system_prompt),
        )
        return response.text or ""


class _OpenAIProvider(_LlmProvider):
    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        try:
            from openai import OpenAI  # type: ignore[import-untyped]
        except ImportError as exc:
            raise RuntimeError("openai SDK not installed. Run: uv pip install -e '.[ai]'") from exc

        self._client = OpenAI(
            api_key=api_key or None,
            base_url=base_url or None,
        )
        self._model = model

    def complete(self, system_prompt: str, user_text: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
        )
        return response.choices[0].message.content or ""


def _build_provider(config: AiPolishConfig) -> _LlmProvider:
    if config.provider == "gemini":
        return _GeminiProvider(api_key=config.api_key, model=config.model)
    if config.provider == "openai":
        return _OpenAIProvider(
            api_key=config.api_key,
            model=config.model,
            base_url=config.base_url,
        )
    raise ValueError(f"Unknown AI provider: {config.provider!r}")


class TextPolisher:
    """Polish raw transcription text via an LLM.

    Falls back to the original text on timeout or API error,
    so the app never hangs or crashes.
    """

    def __init__(self, config: AiPolishConfig) -> None:
        self._system_prompt = config.system_prompt
        self._provider = _build_provider(config)
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="polisher")
        logger.info("TextPolisher ready (provider=%s, model=%s)", config.provider, config.model)

    def polish(self, raw_text: str) -> str:
        """Return polished text, or *raw_text* if the API fails/times out."""
        if not raw_text:
            return raw_text

        future = self._executor.submit(self._provider.complete, self._system_prompt, raw_text)
        try:
            result = future.result(timeout=_POLISH_TIMEOUT_SECONDS)
            logger.info("Polished text (%d → %d chars)", len(raw_text), len(result))
            return result
        except FuturesTimeoutError:
            logger.warning("AI polish timed out — using raw transcription")
            return raw_text
        except Exception:
            logger.exception("AI polish error — using raw transcription")
            return raw_text

    def close(self) -> None:
        """Shut down the background thread pool."""
        self._executor.shutdown(wait=False)
        logger.info("TextPolisher closed")
