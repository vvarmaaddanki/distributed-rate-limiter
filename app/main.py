"""
Main FastAPI application.
This project was created and built entirely by the developer.
"""
import asyncio
import logging
import time
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from prometheus_client import CollectorRegistry

from app.core.config import settings
from app.core.algorithms import RateLimiterFactory
from app.integrations.redis import get_redis, get_redis_async
from app.integrations.database import init_async_db
from app.middleware.rate_limiter import RateLimitMiddleware
from app.routes.api_keys import router as api_keys_router
from app.routes.limits import router as limits_router
from app.metrics.prometheus import MetricsCollector
from app.api.schemas import HealthResponse

# Global registry for Prometheus metrics
REGISTRY = CollectorRegistry()

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Distributed Rate Limiter",
    description="API rate limiting service with distributed state management",
    version=settings.APP_VERSION,
    docs_url=None,
    redoc_url=None,
    openapi_url="/openapi.json",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate Limit Middleware
app.add_middleware(RateLimitMiddleware)

# Register routers
app.include_router(api_keys_router, prefix="/api/v1")
app.include_router(limits_router, prefix="/api/v1")


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting up Distributed Rate Limiter...")

    # Initialize database
    await init_async_db()
    logger.info("Database initialized")

    # Initialize Redis connection (non-critical, fallback to in-memory)
    import os
    if os.getenv("NO_REDIS") == "1":
        logger.info("Redis disabled in tests")
        MetricsCollector.set_redis_status(False)
        return

    try:
        try:
            client = await asyncio.wait_for(get_redis_async(), timeout=1.0)
            if client:
                await client.ping()
                logger.info("Redis connected successfully")
                MetricsCollector.set_redis_status(True)
            else:
                logger.warning("Redis client creation failed")
                MetricsCollector.set_redis_status(False)
        except asyncio.TimeoutError:
            logger.warning("Redis connection timed out - running in degraded mode")
            MetricsCollector.set_redis_status(False)
    except Exception as e:
        logger.warning(f"Redis connection failed: {e}")
        MetricsCollector.set_redis_status(False)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down...")
    try:
        from app.integrations.redis import close_redis
        await close_redis()
    except Exception as e:
        logger.warning(f"Error closing Redis: {e}")


@app.get("/api/v1/health", response_model=HealthResponse, include_in_schema=False)
async def health_check():
    """Health check endpoint."""
    redis_ok = False
    db_ok = False

    try:
        client = await get_redis_async()
        await client.ping()
        redis_ok = True
    except Exception:
        pass

    try:
        from app.integrations.database import check_db_connection
        db_ok = await check_db_connection()
    except Exception:
        pass

    return HealthResponse(
        status="healthy" if redis_ok else "degraded",
        redis_connected=redis_ok,
        database_connected=db_ok,
    )


@app.get("/api/v1/metrics", include_in_schema=False)
async def metrics():
    """Prometheus metrics endpoint."""
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    # Use the registry from MetricsCollector
    registry = MetricsCollector.get_registry()
    return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    """Custom Swagger UI."""
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=f"{settings.APP_NAME} - Swagger UI"
    )


@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "API rate limiting service with distributed state management",
        "endpoints": {
            "health": "/api/v1/health",
            "metrics": "/api/v1/metrics",
            "api_keys": "/api/v1/keys",
            "limits": "/api/v1/limits",
        }
    }