import asyncio

from app.providers import chat_completion, provider_config


def clear_provider_env(monkeypatch):
    for key in (
        "GEMINI_API_KEY", "GEMINI_MODEL", "NEXUS_LLM_BASE_URL",
        "NEXUS_LLM_MODEL", "NEXUS_LLM_API_KEY", "OLLAMA_MODEL",
        "OLLAMA_BASE_URL",
    ):
        monkeypatch.delenv(key, raising=False)


def test_provider_config_reports_unconfigured(monkeypatch):
    clear_provider_env(monkeypatch)
    assert provider_config() == {
        "provider": "none",
        "model": None,
        "configured": False,
    }


def test_provider_config_prefers_gemini_without_exposing_secret(monkeypatch):
    clear_provider_env(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "test-secret")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    result = provider_config()
    assert result == {
        "provider": "Google Gemini API",
        "model": "gemini-test",
        "configured": True,
    }
    assert "test-secret" not in repr(result)


def test_provider_config_supports_openai_compatible_endpoint(monkeypatch):
    clear_provider_env(monkeypatch)
    monkeypatch.setenv("NEXUS_LLM_BASE_URL", "https://example.invalid/v1/")
    monkeypatch.setenv("NEXUS_LLM_MODEL", "test-model")
    assert provider_config()["provider"] == "OpenAI-compatible endpoint"


def test_provider_config_supports_ollama(monkeypatch):
    clear_provider_env(monkeypatch)
    monkeypatch.setenv("OLLAMA_MODEL", "local-test")
    assert provider_config()["provider"] == "Ollama"


def test_chat_completion_returns_none_when_no_provider(monkeypatch):
    clear_provider_env(monkeypatch)
    assert asyncio.run(chat_completion([{"role": "user", "content": "hello"}])) is None
