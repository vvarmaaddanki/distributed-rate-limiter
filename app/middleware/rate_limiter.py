"""Rate limiting middleware for FastAPI."""
import time
from typing import Callable, Optional, Dict, Any, Tuple
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import jwt

from app.core.config import settings
from app.core.algorithms import (
    SlidingWindowLogAlgorithm,
    SlidingWindowCounterAlgorithm,
    TokenBucketAlgorithm,
    FixedWindowAlgorithm,
    AlgorithmType
)
from app.integrations.redis import get_redis_client
from app.api.schemas import SubscriptionTier


class RateLimitMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware for rate limiting."""

    ALGORITHM_MAP = {
        'sliding_window_log': SlidingWindowLogAlgorithm,
        'sliding_window_counter': SlidingWindowCounterAlgorithm,
        'token_bucket': TokenBucketAlgorithm,
        'fixed_window': FixedWindowAlgorithm,
    }

    def __init__(
        self,
        app: ASGIApp,
        exclude_paths: Optional[list] = None,
        default_algorithm: str = 'sliding_window_log',
        default_tier: str = 'free',
        tier_limits: Optional[Dict[str, Dict[str, int]]] = None,
    ):
        super().__init__(app)
        self.exclude_paths = exclude_paths or []
        self.default_algorithm = default_algorithm
        self.default_tier = default_tier
        self.tier_limits = tier_limits or {
            'free': {'requests': 100, 'window': 60},
            'pro': {'requests': 1000, 'window': 60},
            'enterprise': {'requests': 10000, 'window': 60},
        }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with rate limiting."""
        # Skip rate limiting for excluded paths
        if self._should_exclude(request.url.path):
            return await call_next(request)

        # Get rate limit key and config
        key_type, identifier = await self._get_limit_key(request)
        if key_type is None:
            return await call_next(request)

        # Get algorithm and limits
        algorithm_name = self.default_algorithm
        tier = self._get_request_tier(request, identifier)
        limits = self.tier_limits.get(tier, self.tier_limits[self.default_tier])

        # Get or create algorithm
        algorithm_class = self.ALGORITHM_MAP.get(algorithm_name, SlidingWindowLogAlgorithm)
        algorithm = algorithm_class()

        # Check rate limit
        is_allowed, remaining, retry_after = await self._check_rate_limit(
            algorithm, identifier, limits['requests'], limits['window']
        )

        # Add rate limit headers
        response = await call_next(request)
        response.headers['X-RateLimit-Remaining'] = str(remaining)
        response.headers['X-RateLimit-Limit'] = str(limits['requests'])

        if retry_after:
            response.headers['Retry-After'] = str(retry_after)

        if not is_allowed:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Try again in {retry_after} seconds."
            )

        return response

    def _should_exclude(self, path: str) -> bool:
        """Check if path should be excluded from rate limiting."""
        for exclude_path in self.exclude_paths:
            if path.startswith(exclude_path) or path == exclude_path:
                return True
        return False

    async def _get_limit_key(self, request: Request) -> Tuple[str, Optional[str]]:
        """Get the key type and identifier for rate limiting."""
        # Check for API key header first
        api_key = request.headers.get('X-API-Key')
        if api_key:
            return 'api_key', api_key

        # Check for JWT token
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header[7:]
            try:
                payload = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
                return 'user', str(payload.get('user_id'))
            except jwt.PyJWTError:
                pass

        # Fall back to IP-based rate limiting
        forwarded = request.headers.get('X-Forwarded-For')
        if forwarded:
            ip = forwarded.split(',')[0].strip()
        else:
            ip = request.client.host if request.client else 'unknown'

        return 'ip', ip

    def _get_request_tier(self, request: Request, identifier: str) -> str:
        """Get subscription tier for the request."""
        # From API key
        if identifier.startswith('sk_'):
            # TODO: Lookup in database/cache
            return 'free'

        # From X-Tier header (internal use)
        tier_header = request.headers.get('X-Tier')
        if tier_header in [t.value for t in SubscriptionTier]:
            return tier_header

        return self.default_tier

    async def _check_rate_limit(
        self,
        algorithm: Any,
        key: str,
        max_requests: int,
        window_seconds: int
    ) -> Tuple[bool, int, Optional[int]]:
        """Check rate limit and return result."""
        try:
            redis = get_redis_client()
            result = await algorithm.check(
                redis, key, max_requests, window_seconds
            )
            return result.is_allowed, result.remaining, result.retry_after
        except Exception as e:
            # Log error but don't block request
            print(f"Rate limit check failed: {e}")
            return True, max_requests, None


def setup_rate_limiting(app: FastAPI) -> None:
    """Configure rate limiting middleware on the app."""
    app.add_middleware(
        RateLimitMiddleware,
        exclude_paths=[
            '/health',
            '/metrics',
            '/docs',
            '/openapi.json',
        ],
        default_algorithm=settings.DEFAULT_ALGORITHM or 'sliding_window_log',
        default_tier=settings.DEFAULT_TIER or 'free',
    )