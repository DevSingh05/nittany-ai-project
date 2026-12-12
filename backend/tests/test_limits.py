"""API hardening (issue #87): size limits, readable validation errors, and the rate limit."""

import pytest
from fastapi.testclient import TestClient

from app.ai import llm
from app.api import limits
from app.config import get_settings
from app.demo.personas import MARIA
from app.main import app
from app.schemas import (
    MAX_DOCUMENTS,
    MAX_MESSAGE_CHARS,
    MAX_MESSAGES,
    Facts,
    InterviewResponse,
)

client = TestClient(app)
FACTS = Facts(age=40).model_dump(mode="json")
DOC = MARIA.documents[0].model_dump(mode="json")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    # Set, not deleted: an environment value wins over a developer's local .env file.
    for name, value in (
        ("RATE_LIMIT", "auto"),
        ("ANTHROPIC_API_KEY", ""),
        ("GEMINI_API_KEY", ""),
        ("LLM_PROVIDER", "auto"),
        ("DEMO_MODE", "true"),
    ):
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    for w in limits.WINDOWS.values():
        w.clear()
    yield
    get_settings.cache_clear()
    for w in limits.WINDOWS.values():
        w.clear()


def setenv(monkeypatch, **env):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    get_settings.cache_clear()


def interview(messages=None, **extra):
    return client.post("/api/interview", json={"messages": messages or [], "facts": FACTS, **extra})


def msg(text="hello"):
    return {"role": "user", "content": text}


# ---------- size limits ----------


def test_a_message_at_the_limit_is_accepted_and_one_over_is_rejected():
    assert interview([msg("a" * MAX_MESSAGE_CHARS)]).status_code == 200
    res = interview([msg("ok"), msg("a" * (MAX_MESSAGE_CHARS + 1))])
    assert res.status_code == 422
    assert res.json()["detail"] == (
        f"messages[1].content is too long. The limit is {MAX_MESSAGE_CHARS} characters."
    )


def test_too_many_messages_is_rejected():
    assert interview([msg()] * MAX_MESSAGES).status_code == 200
    res = interview([msg()] * (MAX_MESSAGES + 1))
    assert res.status_code == 422
    assert res.json()["detail"] == (
        f"messages has too many items: {MAX_MESSAGES + 1}. The limit is {MAX_MESSAGES}."
    )


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/api/interview", {"messages": [], "facts": FACTS}),
        ("/api/packet", {"facts": FACTS, "results": []}),
        ("/api/script", {"facts": FACTS, "results": []}),
        ("/api/appeal/preview", {"facts": FACTS}),
        ("/api/bundle/preview", {"facts": FACTS}),
    ],
)
def test_too_many_documents_is_rejected(path, body):
    assert client.post(path, json={**body, "documents": [DOC] * MAX_DOCUMENTS}).status_code == 200
    res = client.post(path, json={**body, "documents": [DOC] * (MAX_DOCUMENTS + 1)})
    assert res.status_code == 422
    assert res.json()["detail"] == (
        f"documents has too many items: {MAX_DOCUMENTS + 1}. The limit is {MAX_DOCUMENTS}."
    )


# ---------- readable validation errors ----------


def test_validation_error_is_a_sentence_with_the_full_list_beside_it():
    res = client.post("/api/interview", json={"messages": [{"role": "user"}]})
    body = res.json()
    assert res.status_code == 422
    assert body["detail"] == "messages[0].content is required. facts is required."
    assert [e["type"] for e in body["errors"]] == ["missing", "missing"]
    assert body["errors"][0]["loc"] == ["body", "messages", 0, "content"]


def test_validation_error_does_not_echo_the_input_back():
    secret = "my case number is 12345 " * 200
    res = interview([msg(secret)])
    assert res.status_code == 422
    assert "12345" not in res.text
    assert all("input" not in e for e in res.json()["errors"])


def test_wrong_type_and_many_errors_are_still_readable():
    res = client.post(
        "/api/interview",
        json={"messages": "hi", "facts": {"age": "old"}, "lang": "fr", "documents": 3},
    )
    detail = res.json()["detail"]
    assert res.status_code == 422
    assert detail.startswith("messages: Input should be a valid list.")
    assert "facts.age: " in detail and detail.endswith("And 1 more.")
    assert len(res.json()["errors"]) == 4


def test_missing_upload_is_a_sentence():
    res = client.post("/api/documents/extract")
    assert res.status_code == 422 and res.json()["detail"] == "file is required."


# ---------- the sliding window ----------


def test_sliding_window_allows_the_limit_then_blocks_then_recovers():
    w = limits.SlidingWindow(window=60)
    assert [w.check("a", 3, now=t) for t in (0, 1, 2)] == [0, 0, 0]
    assert w.check("a", 3, now=3) == pytest.approx(57)  # the first call leaves the window at 60
    assert w.check("b", 3, now=3) == 0  # another client is not affected
    assert w.check("a", 3, now=59.9) > 0
    assert w.check("a", 3, now=60) == 0  # a blocked call is not recorded, so one slot is free
    assert w.check("a", 3, now=60.5) > 0


def test_sliding_window_forgets_old_clients_so_memory_is_bounded():
    w = limits.SlidingWindow(window=60, max_keys=100)
    for i in range(1000):
        w.check(f"client-{i}", 5, now=i * 0.001)
    assert len(w._hits) <= 101
    assert w.check("client-999", 1, now=1.0) > 0  # the most recent client is still remembered


# ---------- when the limit is on ----------


def test_off_in_demo_mode_even_with_a_key(monkeypatch):
    setenv(monkeypatch, DEMO_MODE="true", ANTHROPIC_API_KEY="test-key")
    assert limits.enabled() is False
    assert client.get("/health").json()["rate_limit"] is False
    assert {interview().status_code for _ in range(40)} == {200}


def test_off_without_a_key(monkeypatch):
    setenv(monkeypatch, DEMO_MODE="false")
    assert limits.enabled() is False


@pytest.mark.parametrize("env", [{"ANTHROPIC_API_KEY": "k"}, {"GEMINI_API_KEY": "k"}])
def test_on_when_a_live_key_is_set(monkeypatch, env):
    setenv(monkeypatch, DEMO_MODE="false", **env)
    assert limits.enabled() is True
    assert client.get("/health").json()["rate_limit"] is True


def test_env_switch_overrides_auto(monkeypatch):
    setenv(monkeypatch, DEMO_MODE="true", RATE_LIMIT="on")
    assert limits.enabled() is True
    setenv(monkeypatch, DEMO_MODE="false", ANTHROPIC_API_KEY="k", RATE_LIMIT="off")
    assert limits.enabled() is False


# ---------- the two routes ----------


@pytest.fixture
def live(monkeypatch):
    """Live mode with a key, and the model replaced by a stub. No network."""
    setenv(
        monkeypatch,
        DEMO_MODE="false",
        ANTHROPIC_API_KEY="test-key",
        RATE_LIMIT_INTERVIEW_PER_MINUTE="3",
        RATE_LIMIT_EXTRACT_PER_MINUTE="2",
    )

    def fail(*a, **k):
        raise llm.LLMError("stubbed: no model in tests")

    monkeypatch.setattr(llm, "structured", fail)


def test_interview_is_rate_limited_per_client(live):
    codes = [interview().status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    res = interview()
    assert res.json()["detail"].startswith("Too many requests. This limit is 3 a minute.")
    assert 1 <= int(res.headers["retry-after"]) <= 61
    InterviewResponse.model_validate(  # another client still gets through
        client.post(
            "/api/interview",
            json={"messages": [], "facts": FACTS},
            headers={"x-forwarded-for": "203.0.113.9, 10.0.0.1"},
        ).json()
    )


def test_extract_is_rate_limited_and_counts_separately_from_interview(live):
    def upload():
        return client.post("/api/documents/extract", files={"file": ("stub.png", PNG, "image/png")})

    assert [upload().status_code for _ in range(4)] == [200, 200, 429, 429]
    assert interview().status_code == 200  # its own counter
    assert client.post("/api/evaluate", json={"facts": FACTS}).status_code == 200


def test_other_routes_are_never_rate_limited(live):
    codes = {client.post("/api/evaluate", json={"facts": FACTS}).status_code for _ in range(40)}
    assert codes == {200}


def test_client_key_uses_the_first_forwarded_address(live):
    a = {"x-forwarded-for": "198.51.100.7"}
    body = {"messages": [], "facts": FACTS}
    codes = [client.post("/api/interview", json=body, headers=a).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    assert interview().status_code == 200  # no header: the socket address, a different client
