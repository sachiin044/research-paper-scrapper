from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    app_name: str = "Research Search Engine"
    debug: bool = False
    
    # API Limits & Timeouts
    timeout_seconds: float = 10.0
    max_concurrent_requests: int = 10
    
    # Optional API Keys / Identifiers
    semantic_scholar_api_key: str | None = None
    core_api_key: str | None = None
    crossref_email: str | None = "user@example.com"
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding='utf-8', extra="ignore")

@lru_cache()
def get_settings() -> Settings:
    return Settings()
