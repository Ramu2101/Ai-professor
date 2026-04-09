"""
AI Professor Platform — Backend Configuration
All values are overridable via environment variables or a .env file.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Model
    BASE_MODEL: str = "Qwen/Qwen2.5-0.5B-Instruct"
    ADAPTER_DIR: str = str(PROJECT_ROOT / "outputs" / "checkpoint-final")
    MAX_NEW_TOKENS: int = 1024
    TEMPERATURE: float = 0.7
    TOP_P: float = 0.9

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # System prompt baked into every conversation
    SYSTEM_PROMPT: str = (
        "You are the best AI Professor. You provide exceptional, thoughtful, "
        "and deeply educational answers. You adapt your explanations to the "
        "student's level and always encourage curiosity."
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
