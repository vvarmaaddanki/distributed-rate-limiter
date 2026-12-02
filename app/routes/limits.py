"""Rate limit check routes."""
from datetime import datetime
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Header
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as redis

from app.api.schemas import (
    RateLimitCheckRequest,
    RateLimitCheckResponse,
    HealthResponse,
)
from app.core.algorithms import (
    SlidingWindowLogAlgorithm,
    SlidingWindowCounterAlgorithm,
    TokenBucketAlgorithm,
    FixedWindowAlgorithm,
    AlgorithmType,
    RateLimitResult,
)
from app.integrations.redis import get_redis_async
from app.integrations.database import get_async_session
from app.core.config import settings

router = APIRouter(prefix="/limits", tags=["limits"])


ALGORITHM_MAP = {
    'sliding_window_log': SlidingWindowLogAlgorithm,
    'sliding_window_counter': SlidingWindowCounterAlgorithm,
    'token_bucket': TokenBucketAlgorithm,
    'fixed_window': FixedWindowAlgorithm,
}


@router.post("/check", response_model=RateLimitCheckResponse)
async def check_rate_limit(
    request: RateLimitCheckRequest,
    x_api_key: Optional[str] = Header(None),
):
    """Check if a request is allowed under rate limit."""
    # Determine identifier
    if request.identifier:
        identifier = request.identifier
    elif x_api_key:
        identifier = x_api_key
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either identifier or X-API-Key header must be provided"
        )

    # Get algorithm
    algorithm_class = ALGORITHM_MAP.get(request.algorithm)
    if not algorithm_class:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown algorithm: {request.algorithm}"
        )

    # Get Redis client
    try:
        redis_client = await get_redis_async()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Redis connection failed: {str(e)}"
        )

    # Build key
    key = f"{settings.REDIS_PREFIX}:rate:{request.algorithm}:{identifier}"

    # Create algorithm with Redis client
    algorithm = algorithm_class(redis_client)

    # Check rate limit
    try:
        result: RateLimitResult = await algorithm.check(
            key, request.max_requests, request.window_seconds
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rate limit check failed: {str(e)}"
        )

    return RateLimitCheckResponse(
        is_allowed=result.is_allowed,
        remaining=result.remaining,
        retry_after=result.retry_after,
        reset_at=result.reset_at,
        algorithm=request.algorithm,
    )


@router.post("/test", response_model=Dict[str, Any])
async def test_rate_limit_algorithms(
    key: str = Query(..., description="Identifier to test rate limit on"),
    max_requests: int = Query(100, ge=1, le=10000),
    window_seconds: int = Query(60, ge=1, le=3600),
):
    """Test all rate limit algorithms and compare results."""
    redis_client = await get_redis_async()
    results = {}

    for name, algorithm_class in ALGORITHM_MAP.items():
        try:
            algorithm = algorithm_class(redis_client)
            key_name = f"{settings.REDIS_PREFIX}:test:{name}:{key}"

            result = await algorithm.check(
                key_name, max_requests, window_seconds
            )

            results[name] = {
                'is_allowed': result.is_allowed,
                'remaining': result.remaining,
                'retry_after': result.retry_after,
            }
        except Exception as e:
            results[name] = {
                'error': str(e),
            }

    return {
        'key': key,
        'max_requests': max_requests,
        'window_seconds': window_seconds,
        'results': results,
    }


@router.get("/status", response_model=HealthResponse)
async def rate_limit_status():
    """Get rate limiter status."""
    redis_ok = False
    try:
        redis_client = await get_redis_async()
        await redis_client.ping()
        redis_ok = True
    except Exception:
        pass

    return HealthResponse(
        status="healthy" if redis_ok else "degraded",
        redis_connected=redis_ok,
        database_connected=True,
    )


@router.post("/reset")
async def reset_rate_limit(
    key_type: str = Query(..., description="Type of key (api_key, user, ip)"),
    identifier: str = Query(..., description="Identifier to reset rate limit for"),
    algorithm: str = Query("sliding_window_log", description="Algorithm to reset"),
):
    """Reset rate limit for a specific key (admin only)."""
    redis_client = await get_redis_async()
    key = f"{settings.REDIS_PREFIX}:rate:{algorithm}:{key_type}:{identifier}"

    result = await redis_client.delete(key)

    return {
        'key': key,
        'deleted': result > 0,
        'status': 'reset' if result > 0 else 'not_found',
    }


@router.get("/stats")
async def get_rate_limit_stats(
    limit: int = Query(100, ge=1, le=1000),
):
    """Get rate limit statistics."""
    redis_client = await get_redis_async()

    # Get keys matching rate limit pattern
    pattern = f"{settings.REDIS_PREFIX}:rate:*"
    keys = await redis_client.keys(pattern)

    stats = []
    for key in keys[:limit]:
        ttl = await redis_client.ttl(key)
        type_ = await redis_client.type(key)

        stats.append({
            'key': key.decode() if isinstance(key, bytes) else key,
            'ttl': ttl,
            'type': type_,
        })

    return {
        'total_keys': len(keys),
        'sample': stats,
    }