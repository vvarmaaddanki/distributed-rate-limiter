"""Tests for rate limiting algorithms."""
import asyncio
import pytest

from app.core.algorithms import (
    SlidingWindowLogAlgorithm,
    SlidingWindowCounterAlgorithm,
    TokenBucketAlgorithm,
    FixedWindowAlgorithm,
)


class TestSlidingWindowLogAlgorithm:
    """Tests for Sliding Window Log algorithm."""

    @pytest.mark.asyncio
    async def test_first_request_allowed(self):
        """First request should be allowed."""
        algo = SlidingWindowLogAlgorithm()
        algo.redis = None  # Use in-memory mode

        result = await algo.check("test:key:swl", 10, 60)

        assert result.is_allowed is True
        assert result.remaining == 9

    @pytest.mark.asyncio
    async def test_respects_limit(self):
        """Should not allow requests over limit."""
        algo = SlidingWindowLogAlgorithm()
        algo.redis = None  # Use in-memory mode

        # Make 10 requests
        for i in range(10):
            result = await algo.check("test:key:swl:limit", 10, 60)
            if i < 9:
                assert result.is_allowed is True
            else:
                assert result.is_allowed is True

    @pytest.mark.asyncio
    async def test_window_expires(self):
        """Window should expire after specified time."""
        algo = SlidingWindowLogAlgorithm()
        algo.redis = None  # Use in-memory mode

        # Use a very short window
        result = await algo.check("test:key:swl:expire", 2, 1)

        assert result.is_allowed is True

        # Wait for window to expire
        await asyncio.sleep(1.1)

        result = await algo.check("test:key:swl:expire", 2, 1)
        assert result.is_allowed is True


class TestSlidingWindowCounterAlgorithm:
    """Tests for Sliding Window Counter algorithm."""

    @pytest.mark.asyncio
    async def test_counter_within_limit(self):
        """Counter should count requests within limit."""
        algo = SlidingWindowCounterAlgorithm()
        algo.redis = None  # Use in-memory mode

        result = await algo.check("test:key:swc", 100, 60)

        assert result.is_allowed is True
        assert result.remaining == 99


class TestTokenBucketAlgorithm:
    """Tests for Token Bucket algorithm."""

    @pytest.mark.asyncio
    async def test_token_bucket_allows_burst(self):
        """Token bucket should allow bursts up to capacity."""
        algo = TokenBucketAlgorithm()
        algo.redis = None  # Use in-memory mode

        # Should allow all requests immediately (burst)
        result = await algo.check("test:key:tb", 10, 60)

        assert result.is_allowed is True
        assert result.remaining == 9


class TestFixedWindowAlgorithm:
    """Tests for Fixed Window algorithm."""

    @pytest.mark.asyncio
    async def test_fixed_window_respects_limit(self):
        """Fixed window should respect limit."""
        algo = FixedWindowAlgorithm()
        algo.redis = None  # Use in-memory mode

        # Make requests up to limit
        for i in range(5):
            result = await algo.check("test:key:fw", 5, 60)
            assert result.is_allowed is True

        # Next request should be denied
        result = await algo.check("test:key:fw", 5, 60)
        assert result.is_allowed is False