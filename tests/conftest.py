"""Test configuration and fixtures."""
import pytest
from starlette.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """Create test client for API tests."""
    with TestClient(app, base_url="http://testserver") as ac:
        yield ac