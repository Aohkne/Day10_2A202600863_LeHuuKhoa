from __future__ import annotations

from types import SimpleNamespace

import pytest

from core.config import normalized_provider, require_llm_credentials


def make_settings(**overrides):
    defaults = dict(
        llm_provider="gemini",
        google_api_key=None,
        openai_api_key=None,
        anthropic_api_key=None,
        openrouter_api_key=None,
        custom_llm_base_url=None,
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("gemini", "gemini"),
        ("OpenAI", "openai"),
        ("open-router", "openrouter"),
        ("Custom LLM", "custom"),
        ("anthorpic", "anthropic"),
    ],
)
def test_normalized_provider_handles_casing_and_typos(raw, expected):
    assert normalized_provider(make_settings(llm_provider=raw)) == expected


def test_require_llm_credentials_passes_with_matching_key():
    settings = make_settings(llm_provider="openai", openai_api_key="sk-test")
    require_llm_credentials(settings)  # should not raise


def test_require_llm_credentials_raises_without_key():
    settings = make_settings(llm_provider="openai", openai_api_key=None)
    with pytest.raises(RuntimeError):
        require_llm_credentials(settings)


def test_require_llm_credentials_ollama_needs_no_key():
    settings = make_settings(llm_provider="ollama")
    require_llm_credentials(settings)  # should not raise


def test_require_llm_credentials_rejects_unknown_provider():
    settings = make_settings(llm_provider="not-a-real-provider")
    with pytest.raises(RuntimeError):
        require_llm_credentials(settings)
