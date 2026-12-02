"""Tests for API endpoints."""
import pytest

from app.main import app


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        """Health check should return status."""
        response = client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "redis_connected" in data


class TestApiKeyEndpoints:
    """Tests for API key endpoints."""

    def test_create_api_key(self, client):
        """Should create API key with valid data."""
        response = client.post(
            "/api/v1/keys/",
            json={
                "name": "test-key",
                "tier": "free"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert "key" in data
        assert data["name"] == "test-key"

    def test_list_api_keys(self, client):
        """Should list API keys."""
        response = client.get("/api/v1/keys/")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestRateLimitEndpoints:
    """Tests for rate limit check endpoints."""

    def test_rate_limit_check(self, client):
        """Should check rate limit."""
        response = client.post(
            "/api/v1/limits/check",
            json={
                "identifier": "test-user",
                "algorithm": "sliding_window_log",
                "max_requests": 100,
                "window_seconds": 60
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "is_allowed" in data
        assert "remaining" in data

    def test_rate_limit_check_requires_identifier(self, client):
        """Should require identifier."""
        response = client.post(
            "/api/v1/limits/check",
            json={
                "max_requests": 100,
                "window_seconds": 60
            }
        )

        assert response.status_code == 400