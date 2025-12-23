import os
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"
    
    openai_api_key: str
    openai_model: str = "gpt-4"
    
    pinecone_api_key: str = ""
    pinecone_environment: str = "us-east-1"
    
    tavily_api_key: str = ""
    
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

@lru_cache()
def get_settings():
    return Settings()
