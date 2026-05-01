"""Anthropic SDK wrapper."""

from __future__ import annotations

import time

from anthropic import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncAnthropic,
    RateLimitError,
)

from ageism_audit.clients.base import LLMClient, LLMResponse, TransientLLMError
from ageism_audit.config import get_config


class AnthropicClient(LLMClient):
    name = "claude"

    def __init__(self) -> None:
        cfg = get_config()
        spec = next(m for m in cfg.models if m.name == "claude")
        self.model_id = spec.display_id
        self._client = AsyncAnthropic(api_key=spec.get_api_key())
        self._cfg = cfg

    async def _acomplete_once(self, system: str, user: str) -> LLMResponse:
        start = time.monotonic()
        try:
            message = await self._client.messages.create(
                model=self.model_id,
                max_tokens=self._cfg.max_output_tokens,
                temperature=self._cfg.temperature,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except (APITimeoutError, APIConnectionError, RateLimitError) as exc:
            raise TransientLLMError(str(exc)) from exc
        except APIStatusError as exc:
            if 500 <= exc.status_code < 600:
                raise TransientLLMError(str(exc)) from exc
            raise

        parts: list[str] = []
        for block in message.content:
            text = getattr(block, "text", None)
            if isinstance(text, str):
                parts.append(text)
        text = "".join(parts)
        elapsed = time.monotonic() - start
        return LLMResponse(text=text, elapsed_seconds=elapsed, model_id=self.model_id)
