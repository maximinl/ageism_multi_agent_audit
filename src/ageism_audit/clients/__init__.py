"""LLM client wrappers with a common async interface."""

from ageism_audit.clients.anthropic_client import AnthropicClient
from ageism_audit.clients.base import LLMClient, LLMResponse
from ageism_audit.clients.gemini_client import GeminiClient
from ageism_audit.clients.openai_client import OpenAIClient

__all__ = [
    "AnthropicClient",
    "GeminiClient",
    "LLMClient",
    "LLMResponse",
    "OpenAIClient",
]


def make_client(model_name: str) -> LLMClient:
    """Construct a client by short model name."""
    if model_name == "claude":
        return AnthropicClient()
    if model_name == "gpt":
        return OpenAIClient()
    if model_name == "gemini":
        return GeminiClient()
    msg = f"unknown model name: {model_name}"
    raise ValueError(msg)
