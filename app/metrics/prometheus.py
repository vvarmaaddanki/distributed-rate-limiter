"""Prometheus metrics collection for distributed rate limiter."""
import time
from typing import Optional, Dict, Any
from prometheus_client import (
    Counter, Gauge, Histogram, Summary, CollectorRegistry, CONTENT_TYPE_LATEST
)


class MetricsCollector:
    """Thread-safe Prometheus metrics collector."""

    _registry: Optional[CollectorRegistry] = None
    _redis_connected: bool = False
    _metrics_initialized = False

    @classmethod
    def _get_registry(cls) -> CollectorRegistry:
        """Get or create the metrics registry."""
        if cls._registry is None:
            cls._registry = CollectorRegistry()
        return cls._registry

    @classmethod
    def _ensure_metrics(cls) -> None:
        """Ensure all metrics are registered once."""
        if cls._metrics_initialized:
            return
        cls._metrics_initialized = True
        # Pre-create and register all metrics
        cls._redis_connected_gauge = Gauge(
            'rate_limiter_redis_connected',
            'Redis connection status (1=connected, 0=disconnected)',
            registry=cls._get_registry()
        )
        cls._requests_total_counter = Counter(
            'rate_limiter_requests_total',
            'Total number of rate limit check requests',
            ['algorithm', 'allowed'],
            registry=cls._get_registry()
        )
        cls._allowed_rate_gauge = Gauge(
            'rate_limiter_requests_allowed_rate',
            'Percentage of requests allowed by rate limiter',
            registry=cls._get_registry()
        )
        cls._cache_hits_counter = Counter(
            'rate_limiter_cache_hits_total',
            'Total cache hits',
            ['tier'],
            registry=cls._get_registry()
        )
        cls._cache_misses_counter = Counter(
            'rate_limiter_cache_misses_total',
            'Total cache misses',
            ['tier'],
            registry=cls._get_registry()
        )
        cls._request_duration_histogram = Histogram(
            'rate_limiter_request_duration_seconds',
            'Request processing duration in seconds',
            ['endpoint'],
            registry=cls._get_registry()
        )
        cls._active_keys_gauge = Gauge(
            'rate_limiter_active_keys',
            'Number of active API keys',
            registry=cls._get_registry()
        )

    @classmethod
    def set_redis_status(cls, connected: bool) -> None:
        """Update Redis connection status."""
        cls._redis_connected = connected
        cls._ensure_metrics()
        cls._redis_connected_gauge.set(1 if connected else 0)

    @classmethod
    def get_redis_connected(cls) -> Gauge:
        """Redis connection gauge metric."""
        cls._ensure_metrics()
        return cls._redis_connected_gauge

    @classmethod
    def get_requests_total(cls) -> Counter:
        """Total requests counter."""
        cls._ensure_metrics()
        return cls._requests_total_counter

    @classmethod
    def get_requests_allowed_rate(cls) -> Gauge:
        """Request allowance rate gauge."""
        cls._ensure_metrics()
        return cls._allowed_rate_gauge

    @classmethod
    def get_cache_hits_total(cls) -> Counter:
        """Cache hits counter."""
        cls._ensure_metrics()
        return cls._cache_hits_counter

    @classmethod
    def get_cache_misses_total(cls) -> Counter:
        """Cache misses counter."""
        cls._ensure_metrics()
        return cls._cache_misses_counter

    @classmethod
    def get_request_duration(cls) -> Histogram:
        """Request duration histogram."""
        cls._ensure_metrics()
        return cls._request_duration_histogram

    @classmethod
    def get_active_keys(cls) -> Gauge:
        """Active API keys gauge."""
        cls._ensure_metrics()
        return cls._active_keys_gauge

    @classmethod
    def record_request(cls, algorithm: str, allowed: bool) -> None:
        """Record a rate limit check result."""
        cls.get_requests_total().labels(algorithm=algorithm, allowed=str(allowed)).inc()

    @classmethod
    def record_cache_hit(cls, tier: str) -> None:
        """Record a cache hit."""
        cls.get_cache_hits_total().labels(tier=tier).inc()

    @classmethod
    def record_cache_miss(cls, tier: str) -> None:
        """Record a cache miss."""
        cls.get_cache_misses_total().labels(tier=tier).inc()

    @classmethod
    def set_active_keys_count(cls, count: int) -> None:
        """Set active API keys count."""
        cls.get_active_keys().set(count)

    @classmethod
    def get_registry(cls) -> CollectorRegistry:
        """Get the metrics registry."""
        return cls._get_registry()

    @classmethod
    def reset(cls) -> None:
        """Reset all metrics (for testing)."""
        cls._registry = None
        cls._metrics_initialized = False


# Global metrics instance for backward compatibility
metrics = MetricsCollector()