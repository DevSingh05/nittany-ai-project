from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    anthropic_api_key: str = ""
    # Use the fast model for interactive calls and the strong one for heavy reasoning.
    claude_model: str = "claude-sonnet-5-5"
    claude_model_heavy: str = "claude-opus-5-5"
    cors_origins: list[str] = ["http://localhost:3000"]
    # When true, /api/analyze returns canned output so the demo works without a key.
    demo_mode: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
