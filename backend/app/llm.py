"""Thin wrapper around the Claude API. Every model call in the app goes through here."""

import base64
import json
import re
from typing import Any

import anthropic
from anthropic import Anthropic

from .config import get_settings

# Server-side refusal fallback (routes a declined request to a fallback model in the same call).
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class LLMError(RuntimeError):
    """The model call failed or returned something we can't use."""


# Everything a caller should catch to fall back gracefully: API, network, auth, refusal, bad JSON.
RECOVERABLE_ERRORS: tuple[type[Exception], ...] = (anthropic.AnthropicError, LLMError)


def get_client() -> Anthropic:
    return Anthropic(api_key=get_settings().anthropic_api_key)


def complete(prompt: str, *, system: str = "", heavy: bool = False, max_tokens: int = 2048) -> str:
    settings = get_settings()
    msg = get_client().messages.create(
        model=settings.claude_model_heavy if heavy else settings.claude_model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(block.text for block in msg.content if block.type == "text")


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
