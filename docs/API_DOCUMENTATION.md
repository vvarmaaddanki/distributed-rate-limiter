# API Documentation

## Overview

The Distributed Rate Limiter provides RESTful endpoints for API key management and rate limit checking.

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

### API Key Authentication

Include your API key in the `X-API-Key` header:

```bash
curl -H "X-API-Key: your-api-key-here" http://localhost:8000/api/v1/limits/check
```

### Bearer Token Authentication

Obtain a JWT token from API key creation, then use:

```bash
curl -H "Authorization: Bearer your-jwt-token" http://localhost:8000/api/v1/limits/check
```

## Endpoints

### 1. Create API Key

**POST** `/keys`

Creates a new API key for authentication.

**Request Body:**
```json
{
    "name": "my-api-key",
    "tier": "free",
    "limits": {
        "requests": 100,
        "window": 60
    },
    "metadata": {"description": "API for client X"}
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | string | Yes | Unique name for the key (1-100 chars) |
| tier | enum | No | Subscription tier: free/pro/enterprise |
| limits | object | No | Custom rate limits |
| metadata | object | No | Additional key information |

**Response (201 Created):**
```json
{
    "id": 1,
    "name": "my-api-key",
    "tier": "free",
    "is_active": true,
    "key": "generated-api-key-here",
    "created_at": "2024-01-15T10:30:00Z",
    "limits": {
        "requests": 100,
        "window": 60
    }
}
```

**⚠️ Important:** The `key` field is only returned once. Store it securely!

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/keys \
  -H "Content-Type: application/json" \
  -d '{"name": "test-key", "tier": "pro"}'
```

---

### 2. List API Keys

**GET** `/keys`

Lists all API keys (paginated).

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| skip | int | 0 | Number of records to skip |
| limit | int | 100 | Max records (1-1000) |

**Response (200 OK):**
```json
[
    {
        "id": 1,
        "name": "my-api-key",
        "tier": "free",
        "is_active": true,
        "created_at": "2024-01-15T10:30:00Z",
        "limits": {
            "requests": 100,
            "window": 60
        }
    }
]
```

**Example:**
```bash
curl http://localhost:8000/api/v1/keys?limit=10
```

---

### 3. Delete API Key

**DELETE** `/keys/{key_id}`

Deletes an API key by ID.

**Response (204 No Content)**

**Example:**
```bash
curl -X DELETE http://localhost:8000/api/v1/keys/1
```

---

### 4. Check Rate Limit

**POST** `/limits/check`

Checks if a request is allowed under the specified rate limit.

**Request Body:**
```json
{
    "key_type": "api_key",
    "identifier": null,
    "algorithm": "sliding_window_log",
    "max_requests": 100,
    "window_seconds": 60
}
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| key_type | string | "api_key" | Type: api_key, ip, global |
| identifier | string | null | Specific identifier (uses header if null) |
| algorithm | string | "sliding_window_log" | Rate limiting algorithm |
| max_requests | int | 100 | Maximum requests allowed |
| window_seconds | int | 60 | Time window in seconds |

**Response (200 OK):**
```json
{
    "is_allowed": true,
    "remaining": 99,
    "retry_after": null,
    "reset_at": "2024-01-15T10:31:00Z",
    "algorithm": "sliding_window_log"
}
```

**Rate Limit Exceeded (429 Too Many Requests):**
```json
{
    "is_allowed": false,
    "remaining": 0,
    "retry_after": 45,
    "reset_at": "2024-01-15T10:31:00Z",
    "algorithm": "sliding_window_log"
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/limits/check \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key-here" \
  -d '{"algorithm": "token_bucket", "max_requests": 50, "window_seconds": 30}'
```

---

### 5. Health Check

**GET** `/health`

Returns the health status of the service.

**Response (200 OK):**
```json
{
    "status": "healthy",
    "redis_connected": true,
    "timestamp": "2024-01-15T10:30:00Z"
}
```

**Example:**
```bash
curl http://localhost:8000/api/v1/health
```

---

### 6. Prometheus Metrics

**GET** `/metrics`

Returns Prometheus-formatted metrics for monitoring.

**Response Format:** Prometheus text exposition format

**Example:**
```bash
curl http://localhost:8000/api/v1/metrics
```

---

### 7. Validate Rate Limit Config

**POST** `/limits/validate`

Validates a rate limit configuration.

**Query Parameters:**
- `max_requests` (int): Maximum requests
- `window_seconds` (int): Time window in seconds
- `algorithm` (string, optional): Algorithm to validate

**Response (200 OK):**
```json
{
    "valid": true,
    "algorithm": "sliding_window_log",
    "max_requests": 100,
    "window_seconds": 60,
    "requests_per_minute": 100
}
```

**Example:**
```bash
curl "http://localhost:8000/api/v1/limits/validate?max_requests=1000&window_seconds=60&algorithm=token_bucket"
```

## Rate Limit Headers

All responses include rate limit information:

| Header | Description |
|--------|-------------|
| `X-RateLimit-Limit` | Maximum requests per window |
| `X-RateLimit-Remaining` | Remaining requests in current window |
| `X-RateLimit-Reset` | Unix timestamp when window resets |
| `Retry-After` | Seconds to wait before retrying (429 only) |

**Example Response Headers:**
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1705315800
Retry-After: 25
```

## Error Responses

### 400 Bad Request
```json
{
    "detail": "Validation error"
}
```

### 401 Unauthorized
```json
{
    "detail": "Invalid or expired token"
}
```

### 404 Not Found
```json
{
    "detail": "API key not found"
}
```

### 409 Conflict
```json
{
    "detail": "API key name already exists"
}
```

### 429 Too Many Requests
```json
{
    "error": "Rate limit exceeded",
    "message": "Too many requests. Please try again later.",
    "retry_after": 25
}
```

### 503 Service Unavailable
```json
{
    "error": "Service unavailable",
    "message": "Rate limiter temporarily unavailable"
}
```

## Algorithm Comparison

### Sliding Window Log
- **Accuracy**: Highest - tracks each request
- **Use Case**: Strict limits, billing systems
- **Performance**: 5K-10K RPS per Redis instance

### Sliding Window Counter
- **Accuracy**: High - approximates requests
- **Use Case**: Standard API rate limiting
- **Performance**: 10K-25K RPS per Redis instance

### Token Bucket
- **Accuracy**: Medium - smooths burst traffic
- **Use Case**: APIs with bursty usage patterns
- **Performance**: 20K-50K RPS per Redis instance

### Fixed Window
- **Accuracy**: Low - simple counter resets
- **Use Case**: Simple rate limiting, high volume
- **Performance**: 25K-100K RPS per Redis instance

## WebSocket Support

Rate limits are enforced via HTTP middleware. WebSocket connections inherit the same rate limit key from the initial HTTP handshake.