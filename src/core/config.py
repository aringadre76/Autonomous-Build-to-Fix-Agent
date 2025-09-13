from pydantic import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # API Keys
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    github_token: Optional[str] = None
    gitlab_token: Optional[str] = None
    
    # Database
    database_url: str = "postgresql://postgres:password@localhost:5432/buildfix_db"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # Webhook Configuration
    webhook_secret: Optional[str] = None
    webhook_port: int = 8000
    
    # Unity Configuration
    unity_license_file: Optional[str] = None
    unity_version: str = "2022.3.15f1"
    
    # Agent Configuration
    max_fix_attempts: int = 3
    sandbox_timeout: int = 300
    pr_auto_merge: bool = False
    
    # LLM Configuration
    llm_model: str = "gpt-4"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 4000
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
