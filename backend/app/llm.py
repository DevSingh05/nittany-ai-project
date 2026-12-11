"""Thin wrapper around the Claude API. Every model call in the app goes through here."""

from anthropic import Anthropic

from .config import get_settings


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
