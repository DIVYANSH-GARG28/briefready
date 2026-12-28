from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3000"

    # Database (Supabase PostgreSQL)
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/postgres"

    # AI Provider (Google Gemini Free Tier via Google AI Studio)
    ai_provider: str = "gemini"
    ai_model: str = "gemini-3.5-flash-lite"
    ai_api_key: str = ""
    ai_request_timeout_seconds: int = 30
    ai_max_retries: int = 2
    ai_max_output_tokens: int = 2048
    ai_throttle_rpm: int = 10

    # Supabase Auth (JWKS / JWT)
    supabase_url: str = ""
    supabase_jwt_issuer: str = ""
    supabase_jwt_audience: str = "authenticated"
    supabase_jwks_url: str = ""

    # Limits
    rate_limit_guest_per_minute: int = 10
    rate_limit_auth_per_minute: int = 60
    max_request_chars: int = 15000

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
