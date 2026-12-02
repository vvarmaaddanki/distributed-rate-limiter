# Distributed Rate Limiter

A production-ready distributed API rate limiting service for large-scale applications and technical interviews.

**Author:** A V VARMA  Developer - Built entirely from scratch

## Live Demo

**Deployed at:** https://distributed-rate-limiter.up.railway.app

### Quick Test

```bash
curl https://distributed-rate-limiter.up.railway.app/api/v1/health
```

## Architecture Overview

```
┌─────────────────┐
│   API Gateway   │
│   (Nginx)       │
└────────┬──────────┘
         │
         ▼
┌─────────────────────────────────┐
│   Rate Limiter API              │
│   (FastAPI)                     │
│                                 │
│   ┌─────────────────────────┐   │
│   │  Rate Limiting Core     │   │
│   │  - Sliding Window Log │   │
│   │  - Sliding Window Ctr │   │
│   │  - Token Bucket       │   │
│   │  - Fixed Window       │   │
│   └─────────────────────────┘   │
└─────────────────────────────────┘
```

## Rate Limiting Algorithms

| Algorithm | Accuracy | Performance | Use Case |
|-----------|----------|-------------|----------|
| **Sliding Window Log** | Highest | Lower | Precise limits required |
| **Sliding Window Counter** | High | Medium | Balanced approach |
| **Token Bucket** | Medium | High | Smooth burst handling |
| **Fixed Window** | Lowest | Highest | Simple rate limiting |

## Technology Stack

| Layer | Technology |
|-------|-----------|
| API | FastAPI (Python 3.11+) |
| Store | In-memory (NO_REDIS=1 mode) |
| Gateway | Nginx |
| Monitoring | Prometheus metrics |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/limits/check` | Check rate limit |
| GET | `/api/v1/metrics` | Prometheus metrics |
| POST | `/api/v1/keys` | Create API key (dev only) |

## Health Check

```bash
curl https://distributed-rate-limiter.up.railway.app/api/v1/health
```

Response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "algorithm": "sliding_window_log"
}
```

## Usage Examples

### Check Rate Limit

```bash
curl -X POST https://distributed-rate-limiter.up.railway.app/api/v1/limits/check \
  -H "Content-Type: application/json" \
  -d '{"key": "user123", "max_requests": 5, "window_seconds": 60}'
```

### Health Check

```bash
curl https://distributed-rate-limiter.up.railway.app/api/v1/health
```

### Prometheus Metrics

```bash
curl https://distributed-rate-limiter.up.railway.app/api/v1/metrics
```

## Development

```bash
# Clone and install dependencies
git clone <repo-url>
cd distributed-rate-limiter
pip install -r requirements.txt

# Run locally
uvicorn app.main:app --reload --port 8000
```

## Running Tests

```bash
pytest tests/ -v
```

## Design Interview Insights

This project demonstrates:
- Distributed systems fundamentals
- CAP theorem trade-offs
- Concurrency control with in-memory state
- Graceful degradation patterns
- Production-grade monitoring

See `docs/ARCHITECTURE.md` for deep dive on design decisions.

## License

MIT - Built for learning and production use.
