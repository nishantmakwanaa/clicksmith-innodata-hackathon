"""LLM provider abstraction with explicit offline-deterministic and live env-only modes."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from clicksmith.config import ClickSmithConfig
from clicksmith.errors import LLMProviderError
from clicksmith.security import redact_secrets

ModelT = TypeVar("ModelT", bound=BaseModel)


class LLMProvider(ABC):
    """Abstract provider interface for structured candidate proposals."""

    mode_label: str

    @abstractmethod
    def complete_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[ModelT],
    ) -> ModelT:
        """Return a validated Pydantic model instance."""


class OfflineDeterministicProvider(LLMProvider):
    """Deterministic offline provider used when no live API key is configured.

    Outputs are explicitly labeled ``offline-deterministic`` and never claim
    to come from a live LLM model.
    """

    mode_label = "offline-deterministic"

    def complete_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[ModelT],
    ) -> ModelT:
        raise LLMProviderError(
            "OfflineDeterministicProvider uses curated repository-grounded blueprints "
            "rather than unstructured text generation."
        )


class OpenAICompatibleProvider(LLMProvider):
    """Live OpenAI-compatible provider reading credentials solely from env vars."""

    mode_label = "live-llm"

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        timeout_sec: float = 60.0,
        max_retries: int = 2,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._timeout_sec = timeout_sec
        self._max_retries = max_retries

    def complete_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[ModelT],
    ) -> ModelT:
        url = f"{self._base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self._model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        last_error: str = "Unknown error"
        for _ in range(self._max_retries + 1):
            try:
                response = httpx.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self._timeout_sec,
                )
                response.raise_for_status()
                body = response.json()
                content = body["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                return schema_model.model_validate(parsed)
            except (httpx.HTTPError, KeyError, json.JSONDecodeError, ValidationError) as exc:
                last_error = redact_secrets(str(exc), extra_values=[self._api_key])
        raise LLMProviderError(f"Live LLM structured call failed: {last_error}")


def build_provider(config: ClickSmithConfig) -> LLMProvider:
    """Select an offline or live provider based on configuration and environment."""
    api_key = config.resolve_api_key()
    if config.provider_mode == "offline":
        return OfflineDeterministicProvider()
    if config.provider_mode == "live":
        if not api_key:
            raise LLMProviderError(
                "provider_mode='live' requested, but no API key was found in "
                "CLICKSMITH_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY / GEMINI_API_KEY."
            )
        return OpenAICompatibleProvider(
            api_key=api_key,
            model=config.llm_model,
            base_url=config.llm_base_url,
        )
    # auto mode
    if api_key:
        return OpenAICompatibleProvider(
            api_key=api_key,
            model=config.llm_model,
            base_url=config.llm_base_url,
        )
    return OfflineDeterministicProvider()
