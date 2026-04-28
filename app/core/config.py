from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """
    All application settings loaded from .env file.
    pydantic-settings automatically reads from .env
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
    )

    # App
    app_name: str = "Doctor Appointment System"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: str = "development"

    # Database
    database_url: str
    sync_database_url: str

    # Provider
    ai_provider: str = "groq"

    # Groq — main AI + translation
    groq_api_key: str
    ai_model: str = "openai/gpt-oss-120b"
    translation_model: str = "llama-3.1-8b-instant"

    # OpenRouter (fallback)
    openrouter_api_key  : str = ""
    openrouter_base_url : str = "https://openrouter.ai/api/v1"
    
    # API
    api_prefix: str = "/api/v1"

@lru_cache()          
def get_settings() -> Settings:
    return Settings()


# Global settings instance
settings = get_settings()