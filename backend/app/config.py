"""Application configuration loaded from environment variables."""

import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))


class Settings(BaseSettings):
    """Application settings."""

    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    default_location_city: str = "Beirut"
    default_location_country: str = "Lebanon"
    default_location_code: str = "LB"
    default_location_lat: float = 33.8938
    default_location_lon: float = 35.5018
    default_timezone: str = "Asia/Beirut"
    db_path: str = os.path.join(os.path.dirname(__file__), "..", "data", "chats.db")
    frontend_url: str = "http://localhost:5173"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
