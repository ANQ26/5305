from pydantic_settings import BaseSettings
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    APP_NAME: str = "Fashion AI Incubator"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    DATABASE_URL: str = "sqlite:///./fashion_ai.db"
    
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    
    SUPPLY_CHAIN_API_URL: str = os.getenv("SUPPLY_CHAIN_API_URL", "https://api.supplychain.example.com")
    SUPPLY_CHAIN_API_KEY: Optional[str] = os.getenv("SUPPLY_CHAIN_API_KEY")
    
    MAX_AGENTS: int = 10
    AGENT_TIMEOUT: int = 120
    
    class Config:
        env_file = ".env"

settings = Settings()
