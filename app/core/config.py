"""Application configuration."""
import os
from typing import Optional, Literal, List
from dataclasses import dataclass, field


@dataclass
class Settings:
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "Distributed Rate Limiter"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 1

    # Security
    SECRET_KEY: str = field(default_factory=lambda: os.getenv("SECRET_KEY", "dev-secret-key-change-in-production"))
    API_KEY_HEADER: str = "X-API-Key"

    # Database - using string instead of PostgresDsn
    DB_HOST: str = os.getenv("DB_HOST", os.getenv("POSTGRES_HOST", "localhost"))
    DB_PORT: str = os.getenv("DB_PORT", os.getenv("POSTGRES_PORT", "5432"))
    DB_NAME: str = os.getenv("DB_NAME", os.getenv("POSTGRES_DB", "ratelimiter"))
    DB_USER: str = os.getenv("DB_USER", os.getenv("POSTGRES_USER", "rateuser"))
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", os.getenv("POSTGRES_PASSWORD", "rateguardsupersecretpassword"))
    DB_URL: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""))
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "10"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "20"))

    @property
    def DATABASE_URL(self) -> str:
        if self.DB_URL:
            return self.DB_URL
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def POSTGRES_DSN(self) -> str:
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    POSTGRES_POOL_SIZE: int = 10

    # Redis - using string instead of RedisDsn
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD")
    REDIS_USERNAME: Optional[str] = os.getenv("REDIS_USERNAME")
    REDIS_DECODE_RESPONSES: bool = True
    REDIS_SOCKET_TIMEOUT: int = 5
    REDIS_SOCKET_CONNECT_TIMEOUT: int = 5
    REDIS_PREFIX: str = os.getenv("REDIS_PREFIX", "rl")

    REDIS_DECODE_RESPONSES: bool = True
    REDIS_SOCKET_TIMEOUT: int = 5
    REDIS_SOCKET_CONNECT_TIMEOUT: int = 5

    # Rate Limiter
    DEFAULT_LIMIT: int = 100
    DEFAULT_WINDOW: int = 60  # seconds
    FAIL_MODE: str = "fail_open"
    DEFAULT_ALGORITHM: str = "sliding_window_log"
    DEFAULT_TIER: str = "free"
    API_KEY_SALT: str = os.getenv("API_KEY_SALT", "rate-limiter-salt")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "jwt-secret-change-in-production")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24

    # CORS
    CORS_ORIGINS: List[str] = field(default_factory=lambda: ["*"])

    def validate(self) -> bool:
        """Validate critical settings."""
        if "dev-secret-key" in self.SECRET_KEY and self.ENVIRONMENT == "production":
            raise ValueError("SECRET_KEY must be set in production")
        return True


settings = Settings()