"""Database models using SQLAlchemy - lightweight version."""
import os

# Disable SQLAlchemy due to Windows AppControl restrictions in this environment
HAS_SQLALCHEMY = False

# Fallback base class when SQLAlchemy is unavailable
class Base:
    """Fallback base class when SQLAlchemy is unavailable."""
    __abstract__ = True


class ApiKey(Base):
    """API key model - in-memory representation."""
    __tablename__ = 'api_keys'

    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.name = kwargs.get('name', '')
        self.tier = kwargs.get('tier', 'free')
        self.key_hash = kwargs.get('key_hash', '')
        self.is_active = kwargs.get('is_active', True)
        self.metadata = kwargs.get('metadata', {})
        self.created_at = kwargs.get('created_at')
        self.updated_at = kwargs.get('updated_at')
        self.last_used_at = kwargs.get('last_used_at')


class RateLimitRule(Base):
    """Rate limit rule model for custom rules."""
    __tablename__ = 'rate_limit_rules'

    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.endpoint_pattern = kwargs.get('endpoint_pattern', '')
        self.tier = kwargs.get('tier', 'free')
        self.requests = kwargs.get('requests', 100)
        self.window = kwargs.get('window', 60)
        self.created_at = kwargs.get('created_at')


class RateLimitLog(Base):
    """Rate limit log for analytics."""
    __tablename__ = 'rate_limit_logs'

    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.key_identifier = kwargs.get('key_identifier', '')
        self.algorithm = kwargs.get('algorithm', 'sliding_window_log')
        self.is_allowed = kwargs.get('is_allowed', True)
        self.remaining = kwargs.get('remaining', 100)
        self.retry_after = kwargs.get('retry_after')
        self.endpoint = kwargs.get('endpoint')
        self.timestamp = kwargs.get('timestamp')
        self.metadata = kwargs.get('metadata', {})


class RateLimitSnapshot(Base):
    """Snapshot of rate limit counters for analytics."""
    __tablename__ = 'rate_limit_snapshots'

    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.key_identifier = kwargs.get('key_identifier', '')
        self.algorithm = kwargs.get('algorithm', 'sliding_window_log')
        self.requests_in_window = kwargs.get('requests_in_window', 0)
        self.max_requests = kwargs.get('max_requests', 100)
        self.window_seconds = kwargs.get('window_seconds', 60)
        self.snapshot_at = kwargs.get('snapshot_at')


class HealthCheck(Base):
    """Health check history."""
    __tablename__ = 'health_checks'

    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.service = kwargs.get('service', '')
        self.status = kwargs.get('status', 'unknown')
        self.latency_ms = kwargs.get('latency_ms')
        self.details = kwargs.get('details', {})
        self.checked_at = kwargs.get('checked_at')


class User(Base):
    """User model for JWT authentication."""
    __tablename__ = 'users'

    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.email = kwargs.get('email', '')
        self.username = kwargs.get('username', '')
        self.password_hash = kwargs.get('password_hash', '')
        self.is_active = kwargs.get('is_active', True)
        self.is_verified = kwargs.get('is_verified', False)
        self.tier = kwargs.get('tier', 'free')
        self.created_at = kwargs.get('created_at')
        self.updated_at = kwargs.get('updated_at')
        self.last_login_at = kwargs.get('last_login_at')


# Export all models
__all__ = [
    'Base',
    'ApiKey',
    'RateLimitRule',
    'RateLimitLog',
    'RateLimitSnapshot',
    'HealthCheck',
    'User',
]