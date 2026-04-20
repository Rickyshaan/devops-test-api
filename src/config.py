"""
src/config.py

Application Configuration & Environment Variable Management.

Uses Pydantic's BaseSettings to load and validate all environment
variables from the .env file (or the OS environment) at startup.
"""

from pydantic import BaseSettings, AnyUrl, validator
from typing import List, Optional
import os


class Settings(BaseSettings):
    """
    Central configuration class.
    All values are read from environment variables or a .env file.
    """

    # -----------------------------------------------------------------------
    # Application
    # -----------------------------------------------------------------------
    APP_NAME: str = "Checkout Microservice API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # -----------------------------------------------------------------------
    # Server
    # -----------------------------------------------------------------------
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4

    # -----------------------------------------------------------------------
    # Database
    # -----------------------------------------------------------------------
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/checkout_db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30

    # -----------------------------------------------------------------------
    # Security / JWT
    # -----------------------------------------------------------------------
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_USE_A_STRONG_RANDOM_SECRET"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE: int = 30   # minutes
    REFRESH_TOKEN_EXPIRE: int = 7   # days

    # -----------------------------------------------------------------------
    # Stripe Payment Gateway
    # -----------------------------------------------------------------------
    STRIPE_SECRET_KEY: str = "sk_test_PLACEHOLDER_DO_NOT_USE_IN_PRODUCTION"
    STRIPE_PUBLIC_KEY: str = "pk_test_PLACEHOLDER_DO_NOT_USE_IN_PRODUCTION"
    STRIPE_WEBHOOK_SECRET: str = "whsec_PLACEHOLDER"

    # -----------------------------------------------------------------------
    # CORS
    # -----------------------------------------------------------------------
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]

    # -----------------------------------------------------------------------
    # Redis Cache
    # -----------------------------------------------------------------------
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_TTL: int = 300   # seconds

    # -----------------------------------------------------------------------
    # Logging
    # -----------------------------------------------------------------------
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"   # "json" | "text"

    # -----------------------------------------------------------------------
    # Validators
    # -----------------------------------------------------------------------

    @validator("ALGORITHM")
    def algorithm_must_be_supported(cls, v):
        supported = {"HS256", "HS384", "HS512", "RS256"}
        if v not in supported:
            raise ValueError(f"ALGORITHM must be one of {supported}, got: {v}")
        return v

    @validator("LOG_LEVEL")
    def log_level_must_be_valid(cls, v):
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in valid_levels:
            raise ValueError(f"LOG_LEVEL must be one of {valid_levels}")
        return v.upper()

    @validator("ACCESS_TOKEN_EXPIRE")
    def token_expire_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE must be a positive integer.")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# ---------------------------------------------------------------------------
# Singleton Settings Instance
# ---------------------------------------------------------------------------

settings = Settings()


# ---------------------------------------------------------------------------
# Derived / Computed Values
# ---------------------------------------------------------------------------

def get_database_url() -> str:
    """Return the configured database URL."""
    return settings.DATABASE_URL


def is_production() -> bool:
    """Return True if the environment is production."""
    return not settings.DEBUG


def get_secret_key() -> str:
    """Return the JWT secret key."""
    return settings.SECRET_KEY
