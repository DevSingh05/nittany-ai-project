"""Gemini provider path in app/llm.py: no network, httpx.post is faked."""

import base64

import pytest

from app.ai import llm
from app.config import get_settings


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("LLM_PROVIDER", "auto")
    get_settings.cache_clear()
    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append({"url": url, "headers": headers, "json": json})
        return FakeResponse(fake_post.payload)

    fake_post.payload = {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]}
    monkeypatch.setattr(llm.httpx, "post", fake_post)
    yield fake_post, calls
    get_settings.cache_clear()


def test_auto_picks_gemini_when_only_gemini_key(gemini):
    assert llm.provider() == "gemini"


def test_auto_prefers_anthropic(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("LLM_PROVIDER", "auto")
    get_settings.cache_clear()
    assert llm.provider() == "anthropic"
    get_settings.cache_clear()


def test_structured_translates_image_and_parses_json(gemini):
    _, calls = gemini
    img = llm.image_block(b"\x89PNG fake", "image/png")
    out = llm.structured([img, {"type": "text", "text": "read this"}], schema={"type": "object"})
    assert out == {"ok": True}
    body = calls[0]["json"]
    parts = body["contents"][0]["parts"]
    assert parts[0]["inline_data"]["mime_type"] == "image/png"
    assert base64.b64decode(parts[0]["inline_data"]["data"]) == b"\x89PNG fake"
    assert parts[1] == {"text": "read this"}
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert "JSON Schema" in body["systemInstruction"]["parts"][0]["text"]
    assert calls[0]["headers"]["x-goog-api-key"] == "test-key"


def test_assistant_role_maps_to_model(gemini):
    _, calls = gemini
    msgs = [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
        {"role": "user", "content": "yes"},
    ]
    llm.structured(messages=msgs, schema={"type": "object"})
    assert [c["role"] for c in calls[0]["json"]["contents"]] == ["user", "model", "user"]


def test_blocked_or_empty_raises_recoverable(gemini):
    fake_post, _ = gemini
    fake_post.payload = {"promptFeedback": {"blockReason": "SAFETY"}}
    with pytest.raises(llm.RECOVERABLE_ERRORS):
        llm.structured("x", schema={"type": "object"})
