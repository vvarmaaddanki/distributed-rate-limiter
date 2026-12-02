"""Database integration module - in-memory implementation for this environment."""
from typing import Optional, AsyncGenerator, Any, Dict
import logging
import time
from datetime import datetime

logger = logging.getLogger(__name__)

# In-memory storage for API keys
_MEMORY_STORE: Dict[str, Any] = {}
_KEY_COUNTER = 0


def get_database_url() -> str:
    """Get database URL from settings."""
    from app.core.config import settings

    if settings.DATABASE_URL:
        return settings.DATABASE_URL
    return f"postgresql+asyncpg://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"


def get_engine_url() -> str:
    """Get sync database URL for engine."""
    from app.core.config import settings
    return f"postgresql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"


async def init_db() -> None:
    """Initialize database - in-memory implementation."""
    logger.info("Database initialized (in-memory mode)")


def init_db_sync() -> None:
    """Initialize database - in-memory implementation."""
    logger.info("Database initialized (in-memory mode)")


async def init_async_db() -> None:
    """Initialize async database session factory."""
    global _async_session_factory

    logger.info("Async database session factory initialized (in-memory)")


# Simple in-memory session class
class InMemorySession:
    """Fake async session for in-memory operations."""

    async def execute(self, *args, **kwargs):
        class Result:
            def scalar_one_or_none(self):
                return None

        return Result()

    async def commit(self):
        pass

    async def rollback(self):
        pass

    async def close(self):
        pass


async def get_async_session() -> AsyncGenerator[InMemorySession, None]:
    """Get fake async database session dependency."""
    session = InMemorySession()
    try:
        yield session
    except Exception as e:
        logger.error(f"Database session error: {e}")
        raise


def get_sync_session():
    """Get fake sync database session."""
    return {}


async def check_db_connection() -> bool:
    """Check database connection health - always returns True for in-memory."""
    return True


def close_all_sessions() -> None:
    """Close all pending sessions."""
    pass


# In-memory API Key storage
_api_keys: Dict[int, Dict[str, Any]] = {}


async def get_api_key(key_hash: str) -> Optional[Dict[str, Any]]:
    """Get API key by hash."""
    for key in _api_keys.values():
        if key.get('key_hash') == key_hash:
            return key
    return None


async def create_api_key_record(**kwargs) -> Dict[str, Any]:
    """Create API key record in memory."""
    global _KEY_COUNTER
    _KEY_COUNTER += 1
    key_data = {
        'id': _KEY_COUNTER,
        'created_at': datetime.now().isoformat(),
        **kwargs
    }
    _api_keys[_KEY_COUNTER] = key_data
    return key_data


async def delete_api_key_record(key_id: int) -> bool:
    """Delete API key record."""
    if key_id in _api_keys:
        del _api_keys[key_id]
        return True
    return False


async def list_api_keys(skip: int = 0, limit: int = 100) -> list:
    """List API keys."""
    items = list(_api_keys.values())
    return items[skip:skip + limit]


__all__ = [
    'get_database_url',
    'get_engine_url',
    'init_db',
    'init_db_sync',
    'init_async_db',
    'get_async_session',
    'get_sync_session',
    'check_db_connection',
    'close_all_sessions',
    'get_api_key',
    'create_api_key_record',
    'delete_api_key_record',
    'list_api_keys',
]