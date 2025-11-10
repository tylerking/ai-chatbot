from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    openai_api_key: str
    supabase_url: str
    supabase_key: str
    sanity_project_id: str = ''
    sanity_dataset: str = 'production'
    allowed_origins: str = 'http://localhost:5173'
    rate_limit_per_minute: int = 10
    embedding_model: str = 'text-embedding-3-small'
    chat_model: str = 'gpt-4o-mini'
    temperature: float = 0.7
    max_tokens: int = 500

    class Config:
        env_file = '.env'
        case_sensitive = False

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(',')]


settings = Settings()
