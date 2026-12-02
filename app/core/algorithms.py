"""
Rate limiting algorithms implementing different strategies.
This project was created and built entirely by the developer.
"""
import math
import time
from abc import ABC, abstractmethod
from typing import Optional, NamedTuple, Dict, List
import redis.asyncio as redis

# In-memory storage for fallback when Redis is unavailable
_IN_MEMORY_STORE: Dict[str, List[float]] = {}


class _NoRedisClient:
    """Marker for NoRedis mode."""
    pass


class RateLimitResult(NamedTuple):
    """Result of a rate limit check."""
    is_allowed: bool
    remaining: int
    retry_after: Optional[int]
    reset_at: Optional[float] = None


class RateLimiter(ABC):
    """Abstract base class for rate limiting algorithms."""

    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.redis = redis_client

    def _use_redis(self) -> bool:
        """Check if Redis client is available."""
        if self.redis is None:
            return False
        # Check if this is a mock NoRedisClient by checking for expected Redis methods
        return hasattr(self.redis, 'eval') and hasattr(self.redis, 'ping')

    @abstractmethod
    async def check(
        self, key: str, max_requests: int, window_seconds: int
    ) -> RateLimitResult:
        """Check if request is allowed."""
        pass


class SlidingWindowLogAlgorithm(RateLimiter):
    """Sliding Window Log algorithm - most accurate but storage-intensive."""

    async def check(
        self, key: str, max_requests: int, window_seconds: int
    ) -> RateLimitResult:
        now = time.time()
        window_start = now - window_seconds

        if not self._use_redis():
            # In-memory fallback
            if key not in _IN_MEMORY_STORE:
                _IN_MEMORY_STORE[key] = []

            # Remove old timestamps
            _IN_MEMORY_STORE[key] = [t for t in _IN_MEMORY_STORE[key] if t > window_start]

            # Check and add current request
            if len(_IN_MEMORY_STORE[key]) >= max_requests:
                remaining = max(0, max_requests - len(_IN_MEMORY_STORE[key]))
                # Find oldest to calculate reset
                reset_ts = _IN_MEMORY_STORE[key][0] + window_seconds if _IN_MEMORY_STORE[key] else now + window_seconds
                return RateLimitResult(
                    is_allowed=False,
                    remaining=remaining,
                    retry_after=int(reset_ts - now),
                    reset_at=reset_ts
                )

            _IN_MEMORY_STORE[key].append(now)
            remaining = max_requests - len(_IN_MEMORY_STORE[key])
            reset_ts = min(_IN_MEMORY_STORE[key]) + window_seconds if _IN_MEMORY_STORE[key] else now + window_seconds

            return RateLimitResult(
                is_allowed=True,
                remaining=remaining,
                retry_after=None,
                reset_at=reset_ts
            )

        lua_script = """
        local key = KEYS[1]
        local now = tonumber(ARGV[1])
        local window_start = tonumber(ARGV[2])
        local max_requests = tonumber(ARGV[3])

        redis.call('ZADD', key, now, now)
        redis.call('ZREMRANGEBYSCORE', key, 0, window_start)
        local count = redis.call('ZCARD', key)

        if count == 1 then
            redis.call('EXPIRE', key, ARGV[4])
        end

        return {count, max_requests}
        """

        try:
            result = await self.redis.eval(
                lua_script, 1, key, now, window_start, max_requests, window_seconds
            )
            current_count = result[0]
            remaining = max(0, max_requests - current_count)
            reset_ts = int(window_start + window_seconds)

            return RateLimitResult(
                is_allowed=current_count <= max_requests,
                remaining=remaining,
                retry_after=None if current_count <= max_requests else int(reset_ts - now),
                reset_at=reset_ts
            )
        except redis.ConnectionError:
            raise


class SlidingWindowCounterAlgorithm(RateLimiter):
    """Sliding Window Counter - divides time into buckets."""

    async def check(
        self, key: str, max_requests: int, window_seconds: int
    ) -> RateLimitResult:
        now = time.time()
        bucket_size = window_seconds / 10
        current_bucket = int(now / bucket_size)

        if not self._use_redis():
            # In-memory fallback using simple counter with bucket tracking
            bucket_key = f"{key}:bucket"

            # Get current state
            state = _IN_MEMORY_STORE.get(bucket_key, {})

            # Check if bucket changed (window expired)
            last_bucket = state.get('bucket', -1)
            count = state.get('count', 0)

            if last_bucket != current_bucket:
                # New bucket, reset count
                count = 0

            count += 1

            if count > max_requests:
                remaining = 0
                reset_ts = (current_bucket + 1) * bucket_size
                return RateLimitResult(
                    is_allowed=False,
                    remaining=remaining,
                    retry_after=int(reset_ts - now),
                    reset_at=reset_ts
                )

            # Update state
            _IN_MEMORY_STORE[bucket_key] = {'bucket': current_bucket, 'count': count}
            remaining = max_requests - count
            reset_ts = (current_bucket + 1) * bucket_size

            return RateLimitResult(
                is_allowed=True,
                remaining=remaining,
                retry_after=None,
                reset_at=reset_ts
            )

        lua_script = """
        local key = KEYS[1]
        local bucket = tonumber(ARGV[1])
        local window_seconds = tonumber(ARGV[2])
        local max_requests = tonumber(ARGV[3])

        local current = redis.call('GET', key .. ':current')
        local bucket_val = 0

        if current then
            local parsed = string.match(current, "(%d+):(%d+)")
            if parsed then
                local count = tonumber(string.sub(parsed, 1, #parsed))
                local prev_bucket = tonumber(string.sub(parsed, #parsed - 9))
                if prev_bucket ~= bucket then
                    bucket_val = 0
                else
                    bucket_val = count
                end
            end
        end

        bucket_val = bucket_val + 1
        redis.call('SET', key .. ':current', bucket_val .. ':' .. bucket, 'EX', window_seconds + 1)

        local remaining = math.max(0, max_requests - bucket_val)
        local reset_ts = (bucket + 1) * ARGV[3] / 10

        return {bucket_val, remaining, reset_ts}
        """

        try:
            result = await self.redis.eval(
                lua_script, 1, key, current_bucket, window_seconds, max_requests
            )
            request_count = result[0]
            remaining = max(0, max_requests - request_count)
            reset_ts = result[2]

            return RateLimitResult(
                is_allowed=request_count <= max_requests,
                remaining=remaining,
                retry_after=None if request_count <= max_requests else int(reset_ts - now),
                reset_at=float(reset_ts) if reset_ts else None
            )
        except redis.ConnectionError:
            raise


class TokenBucketAlgorithm(RateLimiter):
    """Token Bucket algorithm - allows bursts and smooth pacing."""

    def __init__(self, redis_client: Optional[redis.Redis] = None, refill_rate: float = 1.0):
        super().__init__(redis_client)
        self.refill_rate = refill_rate

    async def check(
        self, key: str, max_requests: int, window_seconds: int
    ) -> RateLimitResult:
        now = time.time()
        capacity = max_requests
        refill_rate = max_requests / window_seconds

        if not self._use_redis():
            # In-memory fallback
            bucket_key = f"{key}:bucket"

            state = _IN_MEMORY_STORE.get(bucket_key, {})

            tokens = state.get('tokens', capacity)
            last_refill = state.get('last_refill', now)

            elapsed = max(0, now - last_refill)
            tokens = min(capacity, tokens + (elapsed * refill_rate))

            if tokens >= 1:
                tokens -= 1
                _IN_MEMORY_STORE[bucket_key] = {'tokens': tokens, 'last_refill': now}
                return RateLimitResult(
                    is_allowed=True,
                    remaining=int(tokens),
                    retry_after=None,
                    reset_at=None
                )
            else:
                retry_after = int((1 - tokens) / refill_rate)
                return RateLimitResult(
                    is_allowed=False,
                    remaining=int(tokens),
                    retry_after=retry_after,
                    reset_at=None
                )

        lua_script = """
        local key = KEYS[1]
        local now = tonumber(ARGV[1])
        local capacity = tonumber(ARGV[2])
        local refill_rate = tonumber(ARGV[3])

        local data = redis.call('HMGET', key, 'tokens', 'last_refill')

        local tokens = capacity
        local last_refill = now

        if data[1] and data[2] then
            tokens = tonumber(data[1])
            last_refill = tonumber(data[2])

            local elapsed = math.max(0, now - last_refill)
            local new_tokens = elapsed * refill_rate

            tokens = math.min(capacity, tokens + new_tokens)
        end

        if tokens >= 1 then
            tokens = tokens - 1
            redis.call('HMSET', key, 'tokens', tokens, 'last_refill', now)
            redis.call('PEXPIRE', key, math.ceil(capacity / refill_rate * 1000))
            return {1, math.floor(tokens)}
        else
            return {0, math.floor(tokens)}
        end
        """

        try:
            result = await self.redis.eval(
                lua_script, 1, key, now, capacity, refill_rate
            )
            allowed = result[0] == 1
            remaining = result[1]

            return RateLimitResult(
                is_allowed=allowed,
                remaining=remaining,
                retry_after=None if allowed else int((1 - remaining) / refill_rate),
                reset_at=None
            )
        except redis.ConnectionError:
            raise


class FixedWindowAlgorithm(RateLimiter):
    """Fixed Window algorithm - simple counter that resets at fixed intervals."""

    async def check(
        self, key: str, max_requests: int, window_seconds: int
    ) -> RateLimitResult:
        now = time.time()
        window_start = int(now / window_seconds) * window_seconds

        if not self._use_redis():
            # In-memory fallback
            window_key = f"{key}:window:{window_start}"

            if window_key not in _IN_MEMORY_STORE:
                _IN_MEMORY_STORE[window_key] = 0

            _IN_MEMORY_STORE[window_key] += 1
            current_count = _IN_MEMORY_STORE[window_key]

            if current_count <= max_requests:
                remaining = max_requests - current_count
                reset_ts = window_start + window_seconds
                return RateLimitResult(
                    is_allowed=True,
                    remaining=remaining,
                    retry_after=None,
                    reset_at=reset_ts
                )
            else:
                reset_ts = window_start + window_seconds
                return RateLimitResult(
                    is_allowed=False,
                    remaining=0,
                    retry_after=int(reset_ts - now),
                    reset_at=reset_ts
                )

        lua_script = """
        local key = KEYS[1]
        local window_start = tonumber(ARGV[1])
        local max_requests = tonumber(ARGV[2])
        local window_seconds = tonumber(ARGV[3])

        local window_key = key .. ':window:' .. window_start

        local count = redis.call('INCR', window_key)

        if count == 1 then
            redis.call('EXPIRE', window_key, window_seconds + 1)
        end

        local reset_ts = window_start + window_seconds

        return {count, max_requests, reset_ts}
        """

        try:
            result = await self.redis.eval(
                lua_script, 1, key, window_start, max_requests, window_seconds
            )
            current_count = result[0]
            remaining = max(0, max_requests - current_count)
            reset_ts = int(result[2]) if result[2] else None

            return RateLimitResult(
                is_allowed=current_count <= max_requests,
                remaining=remaining,
                retry_after=None if current_count <= max_requests else int(reset_ts - now),
                reset_at=float(reset_ts) if reset_ts else None
            )
        except redis.ConnectionError:
            raise


class RateLimiterFactory:
    """Factory to create rate limiters by algorithm type."""

    ALGORITHMS = {
        "sliding_window_log": SlidingWindowLogAlgorithm,
        "sliding_window_counter": SlidingWindowCounterAlgorithm,
        "token_bucket": TokenBucketAlgorithm,
        "fixed_window": FixedWindowAlgorithm,
    }

    @classmethod
    def create(
        cls, algorithm: str, redis_client: Optional[redis.Redis] = None, **kwargs
    ) -> RateLimiter:
        if algorithm not in cls.ALGORITHMS:
            raise ValueError(f"Unknown algorithm: {algorithm}")

        return cls.ALGORITHMS[algorithm](redis_client, **kwargs)


# Backward compatibility aliases
SlidingWindowLog = SlidingWindowLogAlgorithm
SlidingWindowCounter = SlidingWindowCounterAlgorithm
TokenBucket = TokenBucketAlgorithm
FixedWindow = FixedWindowAlgorithm

AlgorithmType = str