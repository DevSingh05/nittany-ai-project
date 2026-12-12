from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    # Which model provider to use: "auto" picks Claude if ANTHROPIC_API_KEY is set, else Gemini if
    # GEMINI_API_KEY is set. Gemini has a free tier (aistudio.google.com), so it's the no-cost path.
    llm_provider: str = "auto"  # "auto" | "anthropic" | "gemini"
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    # Use the fast model for interactive calls and the strong one for heavy reasoning.
    claude_model: str = "claude-sonnet-5-5"
    claude_model_heavy: str = "claude-opus-5-5"
    cors_origins: list[str] = ["http://localhost:3000"]
    # When true, extraction and the interview return canned output, so the demo works without a key.
    demo_mode: bool = False
    # Demo only: corrupt one number in every interview draft so the provenance guard catches it.
    # Set on the server (GUARD_TAMPER=true). There is no request field for it.
    guard_tamper: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
