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


def get_config() -> RunConfig:
    return RunConfig()


def all_keys_present() -> tuple[bool, list[str]]:
    """Return (ok, missing) reporting which API key env vars are missing."""
    cfg = get_config()
    missing: list[str] = [
        m.api_key_env_var for m in cfg.models if not os.environ.get(m.api_key_env_var)
    ]
    return (len(missing) == 0, missing)
