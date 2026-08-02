import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "EconOS MVP"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    NVIDIA_API_KEY: str = ""
    NVIDIA_MODEL: str = "meta/llama-3.1-8b-instruct"
    FRED_API_KEY: str = ""

    AGENTOS_API_KEY: str = ""
    AGENTOS_WORKSPACE_ID: str = ""
    AGENTOS_ENDPOINT: str = "https://api.theagentos.space"

    MEMORY_ENABLED: bool = False

    DATABASE_URL: str = "sqlite+aiosqlite:///./econos.db"

    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'

settings = Settings()
