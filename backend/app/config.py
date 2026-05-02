from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    anthropic_api_key: str
    database_url: str = "postgresql+asyncpg://nexus:nexus@localhost:5432/nexus"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    router_model: str = "claude-haiku-4-5-20251001"
    agent_model: str = "claude-sonnet-4-6"
    synthesizer_model: str = "claude-sonnet-4-6"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
