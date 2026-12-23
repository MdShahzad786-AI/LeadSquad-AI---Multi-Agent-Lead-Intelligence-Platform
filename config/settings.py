"""
SCOUT Settings & Configuration
Loads environment variables, manages paths, API credentials, and application defaults.
"""
from pathlib import Path
from typing import Optional
import os
from dotenv import load_dotenv

# Base Directory of Project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file
load_dotenv(BASE_DIR / ".env")

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
    from pydantic import Field

    class Settings(BaseSettings):
        model_config = SettingsConfigDict(env_file=".env", extra="ignore")

        # App Info
        APP_NAME: str = Field(default="SCOUT")
        APP_ENV: str = Field(default="development")
        DEBUG: bool = Field(default=True)
        PORT: int = Field(default=8000)

        # Database
        DATABASE_URL: str = Field(default="sqlite:///./scout.db")

        # OpenAI
        OPENAI_API_KEY: Optional[str] = Field(default=None)
        OPENAI_MODEL: str = Field(default="gpt-4o-mini")

        # Google Maps / Places API
        GOOGLE_PLACES_API_KEY: Optional[str] = Field(default=None)

        # Google PageSpeed API
        GOOGLE_PAGESPEED_API_KEY: Optional[str] = Field(default=None)

        # Web Search API
        SEARCH_API_KEY: Optional[str] = Field(default=None)

        # Gmail OAuth
        GMAIL_CLIENT_SECRETS_FILE: str = Field(default="credentials.json")
        GMAIL_TOKEN_FILE: str = Field(default="token.json")

        # Agency Profile Defaults
        AGENCY_NAME: str = Field(default="Apex Digital Growth")
        AGENCY_WEBSITE: str = Field(default="https://apexdigitalgrowth.example.com")
        SENDER_NAME: str = Field(default="Alex Morgan")
        SENDER_EMAIL: str = Field(default="alex@apexdigitalgrowth.example.com")
        SENDER_PHONE: str = Field(default="+1 555-0199")

        # Storage & Paths
        BASE_DIR: Path = BASE_DIR
        REPORTS_DIR: Path = BASE_DIR / "reports" / "generated"

    settings = Settings()

except ImportError:
    # Fallback if pydantic_settings is not installed yet
    class SettingsFallback:
        APP_NAME = os.getenv("APP_NAME", "SCOUT")
        APP_ENV = os.getenv("APP_ENV", "development")
        DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1")
        PORT = int(os.getenv("PORT", 8000))
        DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./scout.db")
        OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
        OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        GOOGLE_PLACES_API_KEY = os.getenv("GOOGLE_PLACES_API_KEY")
        GOOGLE_PAGESPEED_API_KEY = os.getenv("GOOGLE_PAGESPEED_API_KEY")
        SEARCH_API_KEY = os.getenv("SEARCH_API_KEY")
        GMAIL_CLIENT_SECRETS_FILE = os.getenv("GMAIL_CLIENT_SECRETS_FILE", "credentials.json")
        GMAIL_TOKEN_FILE = os.getenv("GMAIL_TOKEN_FILE", "token.json")
        AGENCY_NAME = os.getenv("AGENCY_NAME", "Apex Digital Growth")
        AGENCY_WEBSITE = os.getenv("AGENCY_WEBSITE", "https://apexdigitalgrowth.example.com")
        SENDER_NAME = os.getenv("SENDER_NAME", "Alex Morgan")
        SENDER_EMAIL = os.getenv("SENDER_EMAIL", "alex@apexdigitalgrowth.example.com")
        SENDER_PHONE = os.getenv("SENDER_PHONE", "+1 555-0199")
        BASE_DIR = BASE_DIR
        REPORTS_DIR = BASE_DIR / "reports" / "generated"

    settings = SettingsFallback()

# Ensure reports directory exists
settings.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
