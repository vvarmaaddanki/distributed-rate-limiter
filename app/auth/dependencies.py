"""Authentication dependencies and utilities."""
import hashlib
import secrets
import uuid
from typing import Optional, Annotated
from datetime import datetime, timedelta
import jwt
from fastapi import Depends, HTTPException, Header, Security, status
from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings
from app.models.base import ApiKey


def generate_api_key() -> str:
    """Generate a secure API key."""
    return f"sk_{secrets.token_urlsafe(32)}"


def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage."""
    salted = f"{settings.API_KEY_SALT}{api_key}"
    return hashlib.sha256(salted.encode()).hexdigest()


def verify_api_key(api_key: str, key_hash: str) -> bool:
    """Verify an API key against its hash."""
    return secrets.compare_digest(hash_api_key(api_key), key_hash)


def create_jwt_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
    additional_claims: Optional[dict] = None
) -> str:
    """Create a JWT token."""
    if expires_delta is None:
        expires_delta = timedelta(hours=settings.JWT_EXPIRATION_HOURS)

    expire = datetime.utcnow() + expires_delta

    to_encode = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.utcnow(),
        "jti": str(uuid.uuid4()),
    }

    if additional_claims:
        to_encode.update(additional_claims)

    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM
    )

    return encoded_jwt


async def verify_jwt_token(
    credentials: HTTPAuthorizationCredentials = Security(HTTPBearer())
) -> dict:
    """Verify JWT token and return payload."""
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.PyJWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )


# API Key security scheme
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def get_current_api_key(
    api_key: Optional[str] = Security(api_key_header)
) -> Optional[str]:
    """Get current API key from header."""
    if api_key:
        return api_key
    return None


async def get_api_key_or_user(
    api_key: Optional[str] = Security(api_key_header),
    credentials: HTTPAuthorizationCredentials = Security(HTTPBearer(auto_error=False))
) -> tuple:
    """
    Get either API key or user from JWT token.
    Returns (identifier, auth_type) tuple.
    """
    if api_key:
        return api_key, 'api_key'

    if credentials:
        try:
            payload = jwt.decode(
                credentials.credentials,
                settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM]
            )
            return str(payload.get('sub', 'anonymous')), 'user'
        except jwt.PyJWTError:
            pass

    return 'anonymous', 'none'


def get_api_key_info(api_key: str) -> Optional[dict]:
    """
    Get API key information.
    In production, this would query a database or cache.
    """
    # This is a placeholder - in production, look up the key
    key_hash = hash_api_key(api_key)
    return {
        'key': api_key,
        'key_hash': key_hash,
        'tier': 'free',
        'is_active': True,
    }


# Dependency for getting authenticated user
async def auth_dependency(
    api_key_header=Depends(get_api_key_or_user)
):
    """Authentication dependency for routes."""
    identifier, auth_type = api_key_header
    return {
        'identifier': identifier,
        'auth_type': auth_type,
    }