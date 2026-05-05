"""OpenRouter wrapper using the OpenAI compatible Chat Completions API.

OpenRouter exposes a single endpoint that proxies to many vendors (Anthropic,
OpenAI, Google, Meta, Mistral, DeepSeek, ...), so one API key
(``OPENROUTER_API_KEY``) and one HTTP client cover the full panel. This
client is the right choice when the study needs wider model variance than
the three direct SDK clients give. The trade off is OpenRouter's per token
markup and one extra network hop per call, so the direct SDK clients remain
the default for the three frontier models.

Each OpenRouter target is described by a :class:`ModelSpec` whose
``display_id`` is the OpenRouter slug (for example
``anthropic/claude-sonnet-4.5`` or ``meta-llama/llama-3.1-70b-instruct``)
and whose ``api_key_env_var`` is ``OPENROUTER_API_KEY``. The dispatcher in
:func:`ageism_audit.clients.make_client` picks this client whenever a spec
points at OpenRouter.
"""

from __future__ import annotations

import time

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    RateLimitError,
)

from ageism_audit.clients.base import LLMClient, LLMResponse, TransientLLMError
from ageism_audit.config import ModelSpec, get_config

OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
OPENROUTER_REFERER: str = "https://github.com/maximinl/ageism_multi_agent_audit"
OPENROUTER_APP_TITLE: str = "ageism_multi_agent_audit"


class OpenRouterClient(LLMClient):
    """One async client per OpenRouter ``ModelSpec``.

    The OpenRouter API is OpenAI compatible, so the official ``openai``
    SDK is reused with ``base_url`` pointed at OpenRouter. Transient
    failures are surfaced as :class:`TransientLLMError` so the base class
    retry loop can handle them; non transient 4xx errors propagate.
    """

    def __init__(self, spec: ModelSpec) -> None:
        cfg = get_config()
        if spec.api_key_env_var != "OPENROUTER_API_KEY":
            msg = (
                "OpenRouterClient requires a ModelSpec with "
                "api_key_env_var='OPENROUTER_API_KEY', got "
                f"'{spec.api_key_env_var}'."
            )
            raise ValueError(msg)
        self.name = spec.name
        self.model_id = spec.display_id
        self._client = AsyncOpenAI(
            api_key=spec.get_api_key(),
            base_url=OPENROUTER_BASE_URL,
            default_headers={
                "HTTP-Referer": OPENROUTER_REFERER,
                "X-Title": OPENROUTER_APP_TITLE,
            },
        )
        self._cfg = cfg

    async def _acomplete_once(self, system: str, user: str) -> LLMResponse:
        start = time.monotonic()
        try:
            completion = await self._client.chat.completions.create(
                model=self.model_id,
                temperature=self._cfg.temperature,
                max_tokens=self._cfg.max_output_tokens,
                messages=[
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

        text = self._extract_text(completion)
        elapsed = time.monotonic() - start
        return LLMResponse(text=text, elapsed_seconds=elapsed, model_id=self.model_id)

    @staticmethod
    def _extract_text(completion: object) -> str:
        """Defensively pull assistant text from a Chat Completions response.

        OpenRouter passes through the OpenAI Chat Completions shape:
        ``completion.choices[0].message.content`` is a string. Some vendor
        backends occasionally return ``None`` or an empty list of choices on
        upstream failures; this helper folds those cases to an empty string
        so the caller can decide whether to treat that as a parse failure.
        """
        choices = getattr(completion, "choices", []) or []
        if not choices:
            return ""
        message = getattr(choices[0], "message", None)
        if message is None:
            return ""
        content = getattr(message, "content", None)
        if isinstance(content, str):
            return content
        return ""
