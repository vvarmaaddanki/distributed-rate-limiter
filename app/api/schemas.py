"""Pydantic models for request/response schemas."""
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator, HttpUrl
from enum import Enum


class SubscriptionTier(str, Enum):
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class RequestLimit(BaseModel):
    """Request limit configuration."""
    requests: int = Field(ge=1, le=100000)
    window: int = Field(ge=1, le=86400)  # max 24 hours


class ApiKeyCreate(BaseModel):
    """API key creation request."""
    name: str = Field(..., min_length=1, max_length=100)
    tier: SubscriptionTier = SubscriptionTier.FREE
    limits: Optional[RequestLimit] = None
    metadata: Optional[Dict[str, Any]] = None


class ApiKeyResponse(BaseModel):
    """API key response."""
    id: int
    name: str
    tier: SubscriptionTier
    is_active: bool
    key: Optional[str] = None  # Only returned on creation
    created_at: datetime
    limits: RequestLimit

    class Config:
        from_attributes = True


class ApiKeyUpdate(BaseModel):
    """API key update request."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    tier: Optional[SubscriptionTier] = None
    is_active: Optional[bool] = None
    limits: Optional[RequestLimit] = None


class RateLimitCheckRequest(BaseModel):
    """Rate limit check request."""
    key_type: str = Field(default="api_key")  # api_key, ip, global
    identifier: Optional[str] = None  # API key hash, IP address, etc.
    algorithm: str = Field(default="sliding_window_log")
    max_requests: int = Field(default=100, ge=1, le=10000)
    window_seconds: int = Field(default=60, ge=1, le=86400)


class RateLimitCheckResponse(BaseModel):
    """Rate limit check response."""
    is_allowed: bool
    remaining: int
    retry_after: Optional[int] = None
    reset_at: Optional[datetime] = None
    algorithm: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    redis_connected: bool
    database_connected: Optional[bool] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MetricsResponse(BaseModel):
    """Prometheus metrics response."""
    content: str


class ConfigItem(BaseModel):
    """Configuration item."""
    key: str
    value: Any


class RateLimitRuleCreate(BaseModel):
    """Create rate limit rule."""
    endpoint_pattern: str
    tier: SubscriptionTier = SubscriptionTier.FREE
    requests: int = Field(ge=1)
    window: int = Field(ge=1, le=86400)


class RateLimitRuleResponse(BaseModel):
    """Rate limit rule response."""
    id: int
    endpoint_pattern: str
    tier: SubscriptionTier
    requests: int
    window: int
    created_at: datetime