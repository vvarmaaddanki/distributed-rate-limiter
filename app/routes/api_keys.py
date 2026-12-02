"""API key management routes."""
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
import hashlib

from app.api.schemas import ApiKeyCreate, ApiKeyResponse, ApiKeyUpdate, RequestLimit
from app.models.base import ApiKey
from app.integrations.database import get_async_session, create_api_key_record, delete_api_key_record, list_api_keys
from app.auth.dependencies import generate_api_key, hash_api_key, create_jwt_token

router = APIRouter(prefix="/keys", tags=["api-keys"])


@router.post("/", response_model=ApiKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    request: ApiKeyCreate,
):
    """Create a new API key."""
    # Check if name already exists (using in-memory storage)
    from app.integrations.database import _api_keys
    for key in _api_keys.values():
        if key.get('name') == request.name:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="API key name already exists"
            )

    # Generate and hash the API key
    raw_key = generate_api_key()
    key_hash = hash_api_key(raw_key)

    # Create limits based on tier
    limits = {
        "free": {"requests": 100, "window": 60},
        "pro": {"requests": 1000, "window": 60},
        "enterprise": {"requests": 10000, "window": 60}
    }
    tier_limits = limits.get(request.tier.value, limits["free"])

    # Create API key record
    key_data = await create_api_key_record(
        name=request.name,
        tier=request.tier.value,
        key_hash=key_hash,
        metadata=request.metadata or {}
    )

    # Return with raw key (only shown once)
    response = ApiKeyResponse(
        id=key_data['id'],
        name=key_data['name'],
        tier=key_data['tier'],
        is_active=key_data.get('is_active', True),
        key=raw_key,
        created_at=key_data['created_at'],
        limits=RequestLimit(**tier_limits)
    )

    return response


@router.get("/", response_model=List[ApiKeyResponse])
async def list_api_keys_endpoint(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
):
    """List API keys."""
    api_keys = await list_api_keys(skip=skip, limit=limit)

    return [
        ApiKeyResponse(
            id=ak['id'],
            name=ak['name'],
            tier=ak['tier'],
            is_active=ak.get('is_active', True),
            created_at=ak['created_at'],
            limits=RequestLimit(requests=100, window=60)
        )
        for ak in api_keys
    ]


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    key_id: int,
):
    """Delete an API key."""
    deleted = await delete_api_key_record(key_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )

    return None