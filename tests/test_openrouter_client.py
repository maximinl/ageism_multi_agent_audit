"""Tests for the OpenRouter client and the OpenRouter switch in get_config.

These tests do not make network calls. They cover:

* Each ModelSpec in ``OPENROUTER_MODELS`` is well formed (unique short name,
  vendor prefixed slug, OPENROUTER_API_KEY env var).
* ``get_config()`` returns the OpenRouter panel iff
  ``AGEISM_AUDIT_USE_OPENROUTER`` is truthy.
* ``make_client(name)`` dispatches OpenRouter specs to ``OpenRouterClient``
  and direct SDK specs to their dedicated clients.
* ``OpenRouterClient`` rejects a ModelSpec whose env var is not
  ``OPENROUTER_API_KEY``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from ageism_audit.clients import (
    AnthropicClient,
    GeminiClient,
    OpenAIClient,
    OpenRouterClient,
    make_client,
)
from ageism_audit.config import (
    OPENROUTER_MODELS,
    USE_OPENROUTER_ENV_VAR,
    ModelSpec,
    get_config,
    openrouter_run_config,
)

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture
def openrouter_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Pin OPENROUTER_API_KEY and select the OpenRouter panel for the test."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test_or_key")
    monkeypatch.setenv(USE_OPENROUTER_ENV_VAR, "1")
    yield


@pytest.fixture
def direct_sdk_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Pin direct SDK keys and unselect the OpenRouter panel."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test_anthropic_key")
    monkeypatch.setenv("OPENAI_API_KEY", "test_openai_key")
    monkeypatch.setenv("GOOGLE_API_KEY", "test_google_key")
    monkeypatch.delenv(USE_OPENROUTER_ENV_VAR, raising=False)
    yield


def test_openrouter_models_are_well_formed() -> None:
    assert len(OPENROUTER_MODELS) == 8

    names = [m.name for m in OPENROUTER_MODELS]
    assert len(set(names)) == len(names), "duplicate ModelSpec name in OPENROUTER_MODELS"
    for name in names:
        assert name.startswith("or_"), f"OpenRouter spec name should start with 'or_': {name}"

    for spec in OPENROUTER_MODELS:
        assert spec.api_key_env_var == "OPENROUTER_API_KEY"
        assert "/" in spec.display_id, (
            f"OpenRouter slug should be vendor prefixed (e.g. 'anthropic/...'): {spec.display_id}"
        )


def test_get_config_default_returns_direct_sdk_panel(direct_sdk_env: None) -> None:
    cfg = get_config()
    names = [m.name for m in cfg.models]
    assert names == ["claude", "gpt", "gemini"]


def test_get_config_with_env_var_returns_openrouter_panel(openrouter_env: None) -> None:
    cfg = get_config()
    names = [m.name for m in cfg.models]
    assert names == [m.name for m in OPENROUTER_MODELS]
    assert all(m.api_key_env_var == "OPENROUTER_API_KEY" for m in cfg.models)


@pytest.mark.parametrize("falsy", ["", "0", "false", "no", "off"])
def test_falsy_env_var_keeps_default_panel(
    monkeypatch: pytest.MonkeyPatch, falsy: str
) -> None:
    monkeypatch.setenv(USE_OPENROUTER_ENV_VAR, falsy)
    cfg = get_config()
    assert [m.name for m in cfg.models] == ["claude", "gpt", "gemini"]


def test_openrouter_run_config_has_eight_models() -> None:
    cfg = openrouter_run_config()
    assert len(cfg.models) == 8


def test_make_client_dispatches_openrouter(openrouter_env: None) -> None:
    client = make_client("or_claude_sonnet")
    assert isinstance(client, OpenRouterClient)
    assert client.name == "or_claude_sonnet"
    assert client.model_id == "anthropic/claude-sonnet-4.5"


def test_make_client_dispatches_direct_sdks(direct_sdk_env: None) -> None:
    assert isinstance(make_client("claude"), AnthropicClient)
    assert isinstance(make_client("gpt"), OpenAIClient)
    assert isinstance(make_client("gemini"), GeminiClient)


def test_make_client_rejects_unknown_name(direct_sdk_env: None) -> None:
    with pytest.raises(ValueError, match="unknown model name"):
        make_client("not_a_real_model")


def test_openrouter_client_rejects_non_openrouter_spec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test_anthropic_key")
    bad = ModelSpec(
        name="claude",
        display_id="claude opus 4 7",
        api_key_env_var="ANTHROPIC_API_KEY",
    )
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        OpenRouterClient(bad)


def test_openrouter_client_constructs_with_correct_base_url(
    openrouter_env: None,
) -> None:
    spec = OPENROUTER_MODELS[0]
    client = OpenRouterClient(spec)
    assert client.model_id == spec.display_id
    assert str(client._client.base_url).startswith("https://openrouter.ai/api/v1")
