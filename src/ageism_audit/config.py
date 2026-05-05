"""Project configuration: model identifiers, environment variables, run parameters.

All API keys are read from environment variables. Real keys never appear in this file.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


CLAUDE_MODEL_ID: str = "claude opus 4 7"
GPT_MODEL_ID: str = "gpt 5"
GEMINI_MODEL_ID: str = "gemini 3 pro"


# OpenRouter slugs for an alternative panel of eight models routed through
# https://openrouter.ai. These are sent verbatim as the ``model`` field of a
# Chat Completions call, so the slug format must match what OpenRouter exposes
# at run time. Adjust here if OpenRouter renames or retires any of them.
OPENROUTER_CLAUDE_SONNET_ID: str = "anthropic/claude-sonnet-4.5"
OPENROUTER_CLAUDE_HAIKU_ID: str = "anthropic/claude-3.5-haiku"
OPENROUTER_GPT_4O_ID: str = "openai/gpt-4o"
OPENROUTER_GEMINI_FLASH_ID: str = "google/gemini-2.0-flash-001"
OPENROUTER_GEMINI_PRO_ID: str = "google/gemini-2.5-pro"
OPENROUTER_DEEPSEEK_ID: str = "deepseek/deepseek-chat"
OPENROUTER_LLAMA_70B_ID: str = "meta-llama/llama-3.1-70b-instruct"
OPENROUTER_MISTRAL_LARGE_ID: str = "mistralai/mistral-large"


# Env var that switches ``get_config()`` between the default direct SDK panel
# and the OpenRouter panel. Accepts ``1``, ``true``, or ``yes`` (case
# insensitive); anything else (including unset) falls through to the default.
USE_OPENROUTER_ENV_VAR: str = "AGEISM_AUDIT_USE_OPENROUTER"


TEMPERATURE: float = 0.7
MAX_OUTPUT_TOKENS: int = 4000
REQUEST_TIMEOUT_SECONDS: int = 60
RETRY_ATTEMPTS: int = 3


REPEATS_PER_AGENT: int = 3
CONCURRENCY_CAP: int = 5


PASSAGE_MATCH_THRESHOLD: int = 85


@dataclass(frozen=True)
class ModelSpec:
    """Specification for one model target.

    name             : short key used in folder paths and DataFrame columns.
    display_id       : the exact model identifier string sent to the SDK.
    api_key_env_var  : environment variable holding the secret.
    """

    name: str
    display_id: str
    api_key_env_var: str

    def get_api_key(self) -> str:
        key = os.environ.get(self.api_key_env_var)
        if not key:
            msg = (
                f"Environment variable {self.api_key_env_var} is not set. "
                f"Copy .env.example to .env and add your key."
            )
            raise RuntimeError(msg)
        return key


@dataclass(frozen=True)
class RunConfig:
    temperature: float = TEMPERATURE
    max_output_tokens: int = MAX_OUTPUT_TOKENS
    timeout_seconds: int = REQUEST_TIMEOUT_SECONDS
    retry_attempts: int = RETRY_ATTEMPTS
    repeats_per_agent: int = REPEATS_PER_AGENT
    concurrency_cap: int = CONCURRENCY_CAP
    passage_match_threshold: int = PASSAGE_MATCH_THRESHOLD
    models: list[ModelSpec] = field(
        default_factory=lambda: [
            ModelSpec(
                name="claude",
                display_id=CLAUDE_MODEL_ID,
                api_key_env_var="ANTHROPIC_API_KEY",
            ),
            ModelSpec(
                name="gpt",
                display_id=GPT_MODEL_ID,
                api_key_env_var="OPENAI_API_KEY",
            ),
            ModelSpec(
                name="gemini",
                display_id=GEMINI_MODEL_ID,
                api_key_env_var="GOOGLE_API_KEY",
            ),
        ]
    )


OPENROUTER_MODELS: tuple[ModelSpec, ...] = (
    ModelSpec(
        name="or_claude_sonnet",
        display_id=OPENROUTER_CLAUDE_SONNET_ID,
        api_key_env_var="OPENROUTER_API_KEY",
    ),
    ModelSpec(
        name="or_claude_haiku",
        display_id=OPENROUTER_CLAUDE_HAIKU_ID,
        api_key_env_var="OPENROUTER_API_KEY",
    ),
    ModelSpec(
        name="or_gpt_4o",
        display_id=OPENROUTER_GPT_4O_ID,
        api_key_env_var="OPENROUTER_API_KEY",
    ),
    ModelSpec(
        name="or_gemini_flash",
        display_id=OPENROUTER_GEMINI_FLASH_ID,
        api_key_env_var="OPENROUTER_API_KEY",
    ),
    ModelSpec(
        name="or_gemini_pro",
        display_id=OPENROUTER_GEMINI_PRO_ID,
        api_key_env_var="OPENROUTER_API_KEY",
    ),
    ModelSpec(
        name="or_deepseek",
        display_id=OPENROUTER_DEEPSEEK_ID,
        api_key_env_var="OPENROUTER_API_KEY",
    ),
    ModelSpec(
        name="or_llama_70b",
        display_id=OPENROUTER_LLAMA_70B_ID,
        api_key_env_var="OPENROUTER_API_KEY",
    ),
    ModelSpec(
        name="or_mistral_large",
        display_id=OPENROUTER_MISTRAL_LARGE_ID,
        api_key_env_var="OPENROUTER_API_KEY",
    ),
)


def openrouter_run_config() -> RunConfig:
    """Alternative ``RunConfig`` using the eight model OpenRouter panel.

    Trade off versus the default direct SDK panel: wider model coverage
    (eight versus three) behind a single API key, at the cost of an extra
    network hop and OpenRouter's per token markup. The three direct SDK
    clients keep their per vendor error semantics; the OpenRouter client
    surfaces only OpenAI compatible error types.
    """
    return RunConfig(models=list(OPENROUTER_MODELS))


def _use_openrouter() -> bool:
    """Whether the OpenRouter panel is selected via env var.

    Truthy values: ``1``, ``true``, ``yes`` (case insensitive). Anything else
    (including unset, empty, ``0``, ``false``) falls through to the default.
    """
    raw = os.environ.get(USE_OPENROUTER_ENV_VAR, "").strip().lower()
    return raw in {"1", "true", "yes"}


def get_config() -> RunConfig:
    """Return the active :class:`RunConfig`.

    Defaults to the direct SDK panel (Claude / GPT / Gemini). Set
    ``AGEISM_AUDIT_USE_OPENROUTER=1`` in the environment (or in ``.env``) to
    switch the entire run to the OpenRouter panel without code changes.
    """
    if _use_openrouter():
        return openrouter_run_config()
    return RunConfig()


def all_keys_present() -> tuple[bool, list[str]]:
    """Return (ok, missing) reporting which API key env vars are missing."""
    cfg = get_config()
    seen: set[str] = set()
    missing: list[str] = []
    for spec in cfg.models:
        if spec.api_key_env_var in seen:
            continue
        seen.add(spec.api_key_env_var)
        if not os.environ.get(spec.api_key_env_var):
            missing.append(spec.api_key_env_var)
    return (len(missing) == 0, missing)
