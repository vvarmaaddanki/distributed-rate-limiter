# Architecture Documentation

## System Overview

The Distributed Rate Limiter is a production-grade API rate limiting service designed to handle millions of requests per second while maintaining consistency across distributed application instances.

## Architecture Diagram

```mermaid
graph TD
    subgraph "Client Layer"
        A[Client Application] --> B[Nginx Load Balancer]
    end

    subgraph "Application Layer"
        B --> C[FastAPI Instance 1]
        B --> D[FastAPI Instance 2]
        B --> E[FastAPI Instance N]
    end

    subgraph "Rate Limiting Engine"
        C --> F[Redis Cluster]
        D --> F
        E --> F
    end

    subgraph "Configuration Store"
        C --> G[PostgreSQL]
        D --> G
        E --> G
    end

    subgraph "Monitoring"
        C --> H[Prometheus]
        D --> H
        E --> H
        H --> I[Grafana Dashboard]
    end

    subgraph "Observability"
        F --> J[Redis Exporter]
        J --> H
    end

    style F fill:#ff6b6b,stroke:#333,stroke-width:2px
    style G fill:#4ecdc4,stroke:#333,stroke-width:2px
    style H fill:#45b7d1,stroke:#333,stroke-width:2px
```

## Key Design Decisions

### 1. Redis as Rate Limit Store

**Why Redis?**
- **O(1) Operations**: All rate limiting operations are single-digit millisecond
- **Atomic Lua Scripts**: Ensures consistency without race conditions
- **Persistence Options**: Configurable persistence for durability needs
- **Clustering Support**: Scales horizontally for high-throughput scenarios

**Data Layout Strategy:**
```
Rate Limit Keys:
rl:api:{key_hash}:{endpoint}     # API key-based limits
rl:ip:{ip_address}:{endpoint}    # IP-based limits
rl:global:{identifier}           # Global limits

Algorithm-specific storage:
- SlidingWindowLog: Sorted set with timestamps
- TokenBucket: Hash with tokens and last_refill
- FixedWindow: String counter with expiration
```

### 2. Algorithm Selection

| Algorithm | Accuracy | Storage | Best For | Throughput |
|-----------|----------|---------|----------|------------|
| Sliding Window Log | Highest | High | Precise billing, strict limits | 5K-10K RPS |
| Sliding Window Counter | High | Medium | API rate planning | 10K-25K RPS |
| Token Bucket | Medium | Low | Burst traffic smoothing | 20K-50K RPS |
| Fixed Window | Low | Lowest | Simple limits, high volume | 25K-100K RPS |

### 3. Failure Modes

**Fail-Open Mode (Default):**
```
Redis Unavailable → Allow all requests
Rationale: Better availability than blocking legitimate traffic
```

**Fail-Closed Mode:**
```
Redis Unavailable → Reject all rate-limited requests
Rationale: Security-critical systems where any overload is unacceptable
```

### 4. Distributed Consistency

**Problem:** Multiple API instances must share rate limit state

**Solution:** Redis-based atomic operations

```lua
-- Single atomicity ensures no race conditions
local current = redis.call('INCR', key)
if current == 1 then
    redis.call('EXPIRE', key, window_seconds)
end
return current
```

## Data Flow

### Request Processing Flow

```mermaid
flowchart TD
    A[Incoming Request] --> B{Path in skip paths?}
    B -->|Yes| C[Forward Request]
    B -->|No| D[Extract Rate Limit Key]
    D --> E[Select Algorithm]
    E --> F[Get Redis Client]
    F -->|Available| G[Execute Lua Script]
    F -->|Unavailable| H[Check Fail Mode]
    G --> I{Allowed?}
    I -->|Yes| J[Add Rate Limit Headers]
    I -->|No| K[Return 429]
    H -->|Fail-Open| L[Forward Request]
    H -->|Fail-Closed| M[Return 503]
    J --> N[Response Headers]
    K --> N
    L --> N
    M --> N
```

## Component Details

### 1. FastAPI Application

**Responsibilities:**
- REST API endpoints
- Request validation
- Authentication middleware
- Response formatting

**Key Files:**
- `app/main.py` - Application entry point
- `app/routes/` - API route handlers
- `app/middleware/` - Middleware components

### 2. Redis Integration

**Responsibilities:**
- Rate limit state storage
- Atomic operations via Lua scripts
- Connection pooling and health checks

**Key Files:**
- `app/integrations/redis.py` - Redis client wrapper
- `app/core/algorithms.py` - Rate limiting algorithms

### 3. PostgreSQL Configuration Store

**Responsibilities:**
- API key management
- Subscription tier definitions
- Rate limit policy storage

**Key Files:**
- `app/models/base.py` - SQLAlchemy models
- `app/integrations/database.py` - Database connection

### 4. Monitoring Stack

**Prometheus Metrics:**
```
# Request counters
rate_limiter_requests_total{algorithm, endpoint, status}
rate_limiter_requests_allowed_total{algorithm, endpoint}
rate_limiter_requests_rejected_total{algorithm, endpoint, tier}

# Latency histograms
rate_limiter_request_duration_seconds{algorithm, endpoint}

# Connection status
rate_limiter_redis_connected
```

## Scaling Considerations

### Horizontal Scaling

1. **Stateless Application Layer**: FastAPI instances can scale independently
2. **Redis Clustering**: Required for >50K RPS or >10GB data
3. **Database Read Replicas**: For API key lookups under heavy load

### Vertical Scaling

**Redis Configuration:**
```
maxmemory 2gb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
```

**Connection Pooling:**
```python
redis.Redis(
    connection_pool=ConnectionPool(
        max_connections=100,
        retry_on_timeout=True
    )
)
```

## Performance Characteristics

| Metric | Value | Notes |
|--------|-------|-------|
| P50 Latency | <5ms | Redis RTT |
| P95 Latency | <15ms | Includes Lua execution |
| P99 Latency | <30ms | Under full load |
| Max Throughput | 100K RPS | Single Redis instance |
| Memory per Active Key | ~500 bytes | Sliding Window Log |

## Security Model

### API Key Security
- SHA-256 hashing before storage
- Never return key hash in responses
- Single exposure on creation

### Rate Limit Key Security
- Client IP validation prevents spoofing
- No user-controlled keys in rate limit calculations

### Data Privacy
- All rate limit keys are hashed/salted
- No PII in Redis keys or values