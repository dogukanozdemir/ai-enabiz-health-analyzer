from pydantic_settings import BaseSettings
from typing import List, Union


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./data/health.db"
    llm_provider: str = "openai"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    cors_origins: Union[List[str], str] = "http://localhost:3000,http://localhost:5173"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    @property
    def get_cors_origins(self) -> List[str]:
        """Parse CORS origins - handles both list and comma-separated string"""
        if isinstance(self.cors_origins, str):
            return [origin.strip() for origin in self.cors_origins.split(',')]
        return self.cors_origins


settings = Settings()

