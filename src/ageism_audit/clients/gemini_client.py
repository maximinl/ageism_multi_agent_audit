"""Google genai SDK wrapper (the new unified SDK).

Uses ``from google import genai`` and ``genai.Client(api_key=...)`` per the
unified SDK pattern. The async surface is provided via ``client.aio``.
"""

from __future__ import annotations

import time

from google import genai
from google.genai import types as genai_types

from ageism_audit.clients.base import LLMClient, LLMResponse, TransientLLMError
from ageism_audit.config import get_config


class GeminiClient(LLMClient):
    name = "gemini"

    def __init__(self) -> None:
        cfg = get_config()
        spec = next(m for m in cfg.models if m.name == "gemini")
        self.model_id = spec.display_id
        self._client = genai.Client(api_key=spec.get_api_key())
        self._cfg = cfg

    async def _acomplete_once(self, system: str, user: str) -> LLMResponse:
        start = time.monotonic()
        config = genai_types.GenerateContentConfig(
            system_instruction=system,
            temperature=self._cfg.temperature,
            max_output_tokens=self._cfg.max_output_tokens,
        )
        try:
            response = await self._client.aio.models.generate_content(
                model=self.model_id,
                contents=user,
                config=config,
            )
        except Exception as exc:
            msg = str(exc).lower()
            transient_markers = (
                "timeout",
                "timed out",
                "connection",
                "temporarily unavailable",
                "rate limit",
                "resource exhausted",
                "503",
                "504",
                "500",
            )
            if any(marker in msg for marker in transient_markers):
                raise TransientLLMError(str(exc)) from exc
            raise

        text = getattr(response, "text", "") or ""
        elapsed = time.monotonic() - start
        return LLMResponse(text=text, elapsed_seconds=elapsed, model_id=self.model_id)
