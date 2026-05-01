"""OpenAI SDK wrapper using the Responses API."""

from __future__ import annotations

import time

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI, RateLimitError

from ageism_audit.clients.base import LLMClient, LLMResponse, TransientLLMError
from ageism_audit.config import get_config


class OpenAIClient(LLMClient):
    name = "gpt"

    def __init__(self) -> None:
        cfg = get_config()
        spec = next(m for m in cfg.models if m.name == "gpt")
        self.model_id = spec.display_id
        self._client = AsyncOpenAI(api_key=spec.get_api_key())
        self._cfg = cfg

    async def _acomplete_once(self, system: str, user: str) -> LLMResponse:
        start = time.monotonic()
        try:
            response = await self._client.responses.create(
                model=self.model_id,
                temperature=self._cfg.temperature,
                max_output_tokens=self._cfg.max_output_tokens,
                input=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
        except (APITimeoutError, APIConnectionError, RateLimitError) as exc:
            raise TransientLLMError(str(exc)) from exc
        except APIStatusError as exc:
            if 500 <= exc.status_code < 600:
                raise TransientLLMError(str(exc)) from exc
            raise

        text = self._extract_text(response)
        elapsed = time.monotonic() - start
        return LLMResponse(text=text, elapsed_seconds=elapsed, model_id=self.model_id)

    @staticmethod
    def _extract_text(response: object) -> str:
        """Extract assistant text from a Responses API result, defensively.

        The SDK exposes ``output_text`` as a convenience attribute on most builds.
        Fallback: walk ``response.output`` for content blocks of type ``output_text``.
        """
        text_attr = getattr(response, "output_text", None)
        if isinstance(text_attr, str) and text_attr:
            return text_attr

        out_parts: list[str] = []
        output = getattr(response, "output", []) or []
        for item in output:
            content = getattr(item, "content", []) or []
            for block in content:
                btype = getattr(block, "type", "")
                if btype in {"output_text", "text"}:
                    txt = getattr(block, "text", "") or ""
                    if isinstance(txt, str):
                        out_parts.append(txt)
        return "".join(out_parts)
