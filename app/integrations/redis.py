"""Redis integration module for distributed rate limiting."""
import asyncio
import json
import time
import os
from typing import Optional, Dict, Any, Union
import redis.asyncio as redis
from redis.exceptions import RedisError, ConnectionError, TimeoutError
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global Redis client instance
_redis_client: Optional[redis.Redis] = None
_no_redis = os.getenv("NO_REDIS", "0") == "1"  # Set to "1" to skip Redis in tests


def get_redis_client() -> redis.Redis:
    """Get or create Redis client instance (sync context)."""
    global _redis_client

    if _redis_client is None:
        _redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD,
            username=settings.REDIS_USERNAME,
            decode_responses=True,
            socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
            socket_connect_timeout=settings.REDIS_SOCKET_CONNECT_TIMEOUT,
            health_check_interval=30,
        )

    return _redis_client


async def get_redis_async() -> redis.Redis:
    """Get or create async Redis client instance."""
    global _redis_client

    if _no_redis:
        # Return a mock client that raises errors on use
        class NoRedisClient:
            async def ping(self):
                raise ConnectionError("Redis disabled in tests")
        return NoRedisClient()

    if _redis_client is None:
        _redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD,
            username=settings.REDIS_USERNAME,
            decode_responses=True,
            socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
            socket_connect_timeout=settings.REDIS_SOCKET_CONNECT_TIMEOUT,
            health_check_interval=30,
        )

        return _redis_client

    return _redis_client


def get_redis() -> redis.Redis:
    """Get Redis client for sync operations."""
    return get_redis_client()


async def init_redis() -> redis.Redis:
    """Initialize Redis connection."""
    client = await get_redis_async()
    try:
        await client.ping()
        logger.info("Redis connected successfully")
        return client
    except (ConnectionError, TimeoutError) as e:
        logger.warning(f"Redis connection failed: {e}")
        return None
    except Exception as e:
        logger.warning(f"Redis connection error: {e}")
        return None


async def close_redis() -> None:
    """Close Redis connection."""
    global _redis_client

    if _redis_client is not None:
        try:
            await _redis_client.aclose()
        except Exception as e:
            logger.error(f"Error closing Redis: {e}")
        finally:
            _redis_client = None


def check_redis_connection() -> bool:
    """Check if Redis is connected."""
    try:
        client = get_redis_client()
        return client.ping()
    except RedisError:
        return False


# Key operations
def build_key(key_type: str, identifier: str, prefix: str = "rl") -> str:
    """Build a Redis key for rate limiting."""
    return f"{prefix}:{key_type}:{identifier}"


def build_limit_key(identifier: str, algorithm: str = "default") -> str:
    """Build a rate limit key."""
    return f"rl:limit:{algorithm}:{identifier}"


def build_counter_key(identifier: str, window: int) -> str:
    """Build a counter key for fixed window algorithm."""
    window_start = int(time.time() // window)
    return f"rl:counter:{identifier}:{window_start}"


# Data operations
async def get_value(key: str) -> Optional[str]:
    """Get value from Redis."""
    try:
        client = await get_redis_async()
        return await client.get(key)
    except RedisError as e:
        logger.error(f"Redis GET error for key {key}: {e}")
        return None


async def set_value(key: str, value: Union[str, int, float], ex: Optional[int] = None) -> bool:
    """Set value in Redis."""
    try:
        client = await get_redis_async()
        if ex:
            return await client.set(key, value, ex=ex)
        return await client.set(key, value)
    except RedisError as e:
        logger.error(f"Redis SET error for key {key}: {e}")
        return False


async def get_json(key: str) -> Optional[Dict[str, Any]]:
    """Get JSON value from Redis."""
    value = await get_value(key)
    if value:
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return None
    return None


async def set_json(key: str, data: Dict[str, Any], ex: Optional[int] = None) -> bool:
    """Set JSON value in Redis."""
    try:
        return await set_value(key, json.dumps(data), ex=ex)
    except (TypeError, ValueError) as e:
        logger.error(f"JSON serialization error for key {key}: {e}")
        return False


# Pipeline operations for batch operations
async def pipeline_delete(keys: list) -> bool:
    """Delete multiple keys in a pipeline."""
    try:
        client = await get_redis_async()
        async with client.pipeline() as pipe:
            for key in keys:
                pipe.delete(key)
            await pipe.execute()
        return True
    except RedisError as e:
        logger.error(f"Redis pipeline delete error: {e}")
        return False


# Utility functions
async def increment_counter(key: str, amount: int = 1) -> int:
    """Increment counter and return new value."""
    try:
        client = await get_redis_async()
        return await client.incrby(key, amount)
    except RedisError as e:
        logger.error(f"Redis INCR error for key {key}: {e}")
        return 0


async def expire(key: str, seconds: int) -> bool:
    """Set expiration on key."""
    try:
        client = await get_redis_async()
        return await client.expire(key, ex=seconds)
    except RedisError as e:
        logger.error(f"Redis EXPIRE error for key {key}: {e}")
        return False


async def ttl(key: str) -> int:
    """Get TTL for key."""
    try:
        client = await get_redis_async()
        return await client.ttl(key)
    except RedisError:
        return -1


# Lua script for atomic rate limiting
SLIDING_WINDOW_LOG_SCRIPT = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local max_requests = tonumber(ARGV[3])

-- Remove old timestamps
redis.call('ZREMRANGEBYSCORE', key, 0, now - window)

-- Count current requests
local count = redis.call('ZCARD', key)

if count >= max_requests then
    return {0, max_requests - count, window - (now - redis.call('ZSCAN', key, 1)[2])}
else
    redis.call('ZADD', key, now, now)
    redis.call('EXPIRE', key, window)
    local remaining = max_requests - count - 1
    return {1, remaining, 0}
end
"""

TOKEN_BUCKET_SCRIPT = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local rate = tonumber(ARGV[2])
local capacity = tonumber(ARGV[3])

-- Get current bucket state
local data = redis.call('HMGET', key, 'tokens', 'last_update')
local tokens = tonumber(data[1]) or capacity
local last_update = tonumber(data[2]) or now

-- Calculate tokens to add
local elapsed = now - last_update
local new_tokens = math.min(capacity, tokens + (elapsed * rate))

if new_tokens < 1 then
    -- Not enough tokens, calculate retry time
    local retry_after = math.ceil((1 - new_tokens) / rate)
    return {0, math.floor(new_tokens), retry_after}
else
    -- Consume a token
    new_tokens = new_tokens - 1
    redis.call('HMSET', key, 'tokens', new_tokens, 'last_update', now)
    redis.call('EXPIRE', key, math.ceil(capacity / rate) + 1)
    return {1, math.floor(new_tokens), 0}
end
"""


def get_lua_script(name: str) -> str:
    """Get Lua script by name."""
    scripts = {
        'sliding_window_log': SLIDING_WINDOW_LOG_SCRIPT,
        'token_bucket': TOKEN_BUCKET_SCRIPT,
    }
    return scripts.get(name, '')


# Initialize Redis Lua scripts on startup
async def load_lua_scripts() -> None:
    """Load Lua scripts into Redis."""
    client = await get_redis_async()
    scripts = {
        'sliding_window_log': SLIDING_WINDOW_LOG_SCRIPT,
        'token_bucket': TOKEN_BUCKET_SCRIPT,
    }

    for name, script in scripts.items():
        try:
            await client.script_load(script)
        except RedisError as e:
            logger.error(f"Failed to load Lua script {name}: {e}")


__all__ = [
    'get_redis_client',
    'get_redis_async',
    'get_redis',
    'init_redis',
    'close_redis',
    'check_redis_connection',
    'build_key',
    'build_limit_key',
    'build_counter_key',
    'get_value',
    'set_value',
    'get_json',
    'set_json',
    'pipeline_delete',
    'increment_counter',
    'expire',
    'ttl',
    'SLIDING_WINDOW_LOG_SCRIPT',
    'TOKEN_BUCKET_SCRIPT',
    'get_lua_script',
    'load_lua_scripts',
]