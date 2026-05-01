"""Common base class for LLM clients.

Every client exposes one async method, ``acomplete(system, user)``, returning
an :class:`LLMResponse`. Tenacity retry is layered on transient errors.
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass

from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from ageism_audit.config import get_config


@dataclass
class LLMResponse:
    text: str
    elapsed_seconds: float
    model_id: str


class TransientLLMError(Exception):
    """Raised by client wrappers for retryable failures (timeouts, 5xx, etc.)."""


class LLMClient(ABC):
    """Abstract base. Concrete clients call their SDK in ``_acomplete_once``."""

    name: str = "base"
    model_id: str = ""

    @abstractmethod
    async def _acomplete_once(self, system: str, user: str) -> LLMResponse:
        """One shot call. Raise TransientLLMError on retryable failures."""

    async def acomplete(self, system: str, user: str) -> LLMResponse:
        cfg = get_config()
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(cfg.retry_attempts),
            wait=wait_exponential(multiplier=1.0, min=1.0, max=10.0),
            retry=retry_if_exception_type(TransientLLMError),
            reraise=True,
        ):
            with attempt:
                return await asyncio.wait_for(
                    self._acomplete_once(system, user),
                    timeout=cfg.timeout_seconds,
                )
        msg = "tenacity loop exited without returning"
        raise RuntimeError(msg)
