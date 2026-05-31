"""Configurações da aplicação"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Carregar .env da pasta atual
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)


class Settings(BaseSettings):
    """Configurações da aplicação"""
    
    # API Settings
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "Ollama Message Processor API"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Ollama Settings
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_TEMPERATURE: float = 0.0
    OLLAMA_NUM_PREDICT: int = 512
    OLLAMA_HOST: str = "http://localhost:11434"

    REDIS_URL: str = "redis://localhost:6379/0"

    # Server Settings
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    RELOAD: bool = True

    REDIS_URL: str = "redis://localhost:6379/0"
    
    class Config:
        extra = "ignore"  # Ignorar campos extras


settings = Settings()