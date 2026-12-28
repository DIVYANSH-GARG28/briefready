from unittest.mock import MagicMock
import pytest
from google.genai import errors as genai_errors
from app.ai.base import ProviderError
from app.ai.provider import GeminiProvider, ProviderQuotaError


def test_gemini_provider_rejects_dummy_key():
    with pytest.raises(ProviderError, match="not configured"):
        GeminiProvider(api_key="AIza-dummy-replace-me", model="gemini-2.5-flash-lite")


def test_gemini_provider_parses_structured_output(monkeypatch):
    provider = GeminiProvider(api_key="AIza-real-looking-test-key", model="gemini-2.5-flash-lite")
    fake_resp = MagicMock()
    fake_resp.text = '{"domain": "software", "requirements": [], "questions": []}'
    monkeypatch.setattr(provider.client.models, "generate_content", lambda **kwargs: fake_resp)

    result = provider.extract("Build a five-page website.")
    assert result.domain == "software"
    assert result.requirements == []


def test_gemini_provider_handles_malformed_json(monkeypatch):
    provider = GeminiProvider(api_key="AIza-real-looking-test-key", model="gemini-2.5-flash-lite")
    fake_resp = MagicMock()
    fake_resp.text = "{not valid json"
    monkeypatch.setattr(provider.client.models, "generate_content", lambda **kwargs: fake_resp)

    with pytest.raises(ProviderError, match="malformed structured output"):
        provider.extract("Build a five-page website.")


def test_gemini_provider_handles_429_quota_error(monkeypatch):
    provider = GeminiProvider(api_key="AIza-real-looking-test-key", model="gemini-2.5-flash-lite")

    def _raise_429(**kwargs):
        raise genai_errors.APIError(429, {"error": {"message": "Quota exceeded"}})

    monkeypatch.setattr(provider.client.models, "generate_content", _raise_429)

    with pytest.raises(ProviderQuotaError, match="429"):
        provider.extract("Build a five-page website.")


def test_gemini_provider_handles_timeout(monkeypatch):
    provider = GeminiProvider(api_key="AIza-real-looking-test-key", model="gemini-2.5-flash-lite")

    def _raise_timeout(**kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(provider.client.models, "generate_content", _raise_timeout)

    with pytest.raises(ProviderError, match="timed out"):
        provider.extract("Build a five-page website.")
