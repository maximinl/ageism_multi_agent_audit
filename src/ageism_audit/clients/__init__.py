"""LLM client wrappers with a common async interface."""

from ageism_audit.clients.anthropic_client import AnthropicClient
from ageism_audit.clients.base import LLMClient, LLMResponse
from ageism_audit.clients.gemini_client import GeminiClient
from ageism_audit.clients.openai_client import OpenAIClient
from ageism_audit.clients.openrouter_client import OpenRouterClient
from ageism_audit.config import get_config

__all__ = [
    "AnthropicClient",
    "GeminiClient",
    "LLMClient",
    "LLMResponse",
    "OpenAIClient",
    "OpenRouterClient",
]


def make_client(model_name: str) -> LLMClient:
    """Construct a client for the named model from the active RunConfig.

    Resolution order:

    1. Look up the matching ``ModelSpec`` in ``RunConfig.models``.
    2. If the spec routes through OpenRouter (``api_key_env_var ==
       "OPENROUTER_API_KEY"``), return an :class:`OpenRouterClient`.
    3. Otherwise dispatch on the spec's short name to the dedicated vendor
       client (Anthropic / OpenAI / Gemini).
    """
    cfg = get_config()
    spec = next((m for m in cfg.models if m.name == model_name), None)
    if spec is None:
        msg = f"unknown model name: {model_name}"
        raise ValueError(msg)
    if spec.api_key_env_var == "OPENROUTER_API_KEY":
        return OpenRouterClient(spec)
    if model_name == "claude":
        return AnthropicClient()
    if model_name == "gpt":
        return OpenAIClient()
    if model_name == "gemini":
        return GeminiClient()
    msg = f"no direct SDK client implementation for model name: {model_name}"
    raise ValueError(msg)
