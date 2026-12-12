"""Thin wrapper around the model API. Every model call in the app goes through here.

Callers use Anthropic-style content blocks (image_block, pdf_block). When the provider is Gemini,
those blocks are translated to Gemini parts here, so callers never need to know which one is live.
"""

import base64
import json
import re
from typing import Any

import anthropic
import httpx
from anthropic import Anthropic
from pydantic import ValidationError

from app.config import get_settings

# Server-side refusal fallback (routes a declined request to a fallback model in the same call).
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class LLMError(RuntimeError):
    """The model call failed or returned something we can't use."""


# Everything a caller should catch to fall back gracefully: API, network, auth, refusal, bad JSON.
RECOVERABLE_ERRORS: tuple[type[Exception], ...] = (anthropic.AnthropicError, httpx.HTTPError, LLMError)


def safe_error(e: Exception) -> str:
    """Text for a log line about model output we could not use.

    Names the kind of error and, for a schema error, the fields that failed. It never repeats
    the values: they are what the model read from a person's document or chat, and pydantic's
    own message quotes them (`input_value=...`).
    """
    if isinstance(e, ValidationError):
        where = ", ".join(
            f"{'.'.join(str(x) for x in err['loc']) or 'value'} ({err['type']})"
            for err in e.errors(include_input=False, include_url=False)[:5]
        )
        return f"ValidationError: {where}"
    return type(e).__name__


def get_client() -> Anthropic:
    return Anthropic(api_key=get_settings().anthropic_api_key)


def provider() -> str:
    """The provider in use: "anthropic" or "gemini"."""
    s = get_settings()
    if s.llm_provider in ("anthropic", "gemini"):
        return s.llm_provider
    if s.anthropic_api_key:
        return "anthropic"
    if s.gemini_api_key:
        return "gemini"
    return "anthropic"


def key_set() -> bool:
    """True when the provider in use has an API key configured."""
    s = get_settings()
    return bool(s.anthropic_api_key if provider() == "anthropic" else s.gemini_api_key)


# ---------- content blocks ----------


def image_block(data: bytes, media_type: str) -> dict[str, Any]:
    """Vision input. media_type: image/png, image/jpeg, image/webp or image/gif."""
    return {
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": media_type,
            "data": base64.standard_b64encode(data).decode("ascii"),
        },
    }


def pdf_block(data: bytes) -> dict[str, Any]:
    return {
        "type": "document",
        "source": {
            "type": "base64",
            "media_type": "application/pdf",
            "data": base64.standard_b64encode(data).decode("ascii"),
        },
    }


def file_block(data: bytes, media_type: str) -> dict[str, Any]:
    return pdf_block(data) if media_type == "application/pdf" else image_block(data, media_type)


# ---------- structured output ----------


def _text_of(msg: Any) -> str:
    return "".join(getattr(b, "text", "") for b in msg.content if getattr(b, "type", "") == "text")


def _loads_lenient(text: str) -> dict[str, Any]:
    """Parse a JSON object out of model text (tolerates code fences and leading prose)."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise LLMError("model reply contained no JSON object")
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as e:
        raise LLMError(f"model reply was not valid JSON: {e}") from e
    if not isinstance(data, dict):
        raise LLMError("model reply JSON was not an object")
    return data


def structured(
    content: str | list[dict[str, Any]] | None = None,
    *,
    schema: dict[str, Any],
    system: str = "",
    messages: list[dict[str, Any]] | None = None,
    heavy: bool = False,
    max_tokens: int = 8000,
    effort: str = "medium",
) -> dict[str, Any]:
    """Ask Claude for JSON matching `schema` (JSON Schema) and return it as a dict.

    Pass either `content` (one user turn: text or content blocks, e.g. image_block(...)) or a full
    `messages` list. Uses structured outputs (output_config.format). If the API rejects the request
    shape (400), retries once with the schema in the system prompt and parses JSON leniently.
    Raises LLMError on refusal or unusable output; callers must handle it.
    """
    if messages is None:
        if content is None:
            raise ValueError("pass content or messages")
        messages = [{"role": "user", "content": content}]
    if provider() == "gemini":
        gemini_system = (
            f"{system}\n\nReply with ONLY a JSON object that matches this JSON Schema:\n"
            f"{json.dumps(schema)}"
        )
        return _loads_lenient(_gemini_generate(messages, gemini_system, max_tokens, json_mode=True))
    settings = get_settings()
    model = settings.claude_model_heavy if heavy else settings.claude_model
    client = get_client()

    try:
        msg = client.beta.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            output_config={
                "effort": effort,
                "format": {"type": "json_schema", "schema": schema},
            },
            betas=[FALLBACK_BETA],
            fallbacks="default",
        )
    except anthropic.BadRequestError:
        # Schema or beta not accepted: fall back to prompt-only JSON.
        msg = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=(
                f"{system}\n\nReply with ONLY a JSON object (no prose, no code fences) that "
                f"matches this JSON Schema:\n{json.dumps(schema)}"
            ),
            messages=messages,
        )

    if getattr(msg, "stop_reason", None) == "refusal":
        raise LLMError("model declined the request")
    if getattr(msg, "stop_reason", None) == "max_tokens":
        raise LLMError("model output was cut off")
    return _loads_lenient(_text_of(msg))


# ---------- Gemini (free tier) ----------

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _gemini_parts(content: str | list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Translate Anthropic-style content into Gemini parts."""
    if isinstance(content, str):
        return [{"text": content}]
    parts: list[dict[str, Any]] = []
    for block in content:
        kind = block.get("type")
        if kind == "text":
            parts.append({"text": block["text"]})
        elif kind in ("image", "document") and block.get("source", {}).get("type") == "base64":
            src = block["source"]
            parts.append({"inline_data": {"mime_type": src["media_type"], "data": src["data"]}})
        else:
            raise LLMError(f"unsupported content block for Gemini: {kind}")
    return parts


def _gemini_generate(
    messages: list[dict[str, Any]], system: str, max_tokens: int, *, json_mode: bool = False
) -> str:
    settings = get_settings()
    if not settings.gemini_api_key:
        raise LLMError("GEMINI_API_KEY is not set")
    body: dict[str, Any] = {
        "contents": [
            {
                "role": "model" if m["role"] == "assistant" else "user",
                "parts": _gemini_parts(m["content"]),
            }
            for m in messages
        ],
        # No maxOutputTokens: Gemini counts thinking tokens against it, which truncates answers.
        "generationConfig": {},
    }
    if system.strip():
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if json_mode:
        body["generationConfig"]["responseMimeType"] = "application/json"
    res = httpx.post(
        GEMINI_URL.format(model=settings.gemini_model),
        headers={"x-goog-api-key": settings.gemini_api_key},
        json=body,
        timeout=60,
    )
    res.raise_for_status()
    data = res.json()
    candidates = data.get("candidates") or []
    if not candidates:
        reason = data.get("promptFeedback", {}).get("blockReason", "no candidates")
        raise LLMError(f"Gemini returned no answer ({reason})")
    cand = candidates[0]
    if cand.get("finishReason") == "MAX_TOKENS":
        raise LLMError("model output was cut off")
    text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []))
    if not text:
        raise LLMError(f"Gemini returned empty text ({cand.get('finishReason')})")
    return text
