# Distributed Rate Limiter Service

A production-ready, distributed API rate limiting service built by a developer for large-scale applications and technical interviews.

**Author:** [Your Name/Handle] - This entire project was created end-to-end by the developer.

## Problem Statement

Modern APIs face abuse from bots, scrapers, and malicious clients. Rate limiting protects services by ensuring fair usage while maintaining availability. At scale, rate limits must be consistent across multiple application instances—this is a classic distributed systems challenge.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT                                    │
└───────────────────────┬─────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────────┐
│                    NGINX (Entry Point)                           │
│  - Global rate limiting (basic defense)                        │
│  - Path-based routing                                          │
│  - SSL termination                                             │
└────────┬─────────────────────────────────┬─────────────────────┘
         │                                 │
         ▼                                 ▼
┌─────────────────┐             ┌───────────────────────┐
│   API Gateway   │             │  Rate Limiter API     │
│   (FastAPI)     │────────────│   (FastAPI Core)      │
│                 │             │                       │
└────────┬────────┘             └───────────┬───────────┘
         │                                  │
         │                                  ▼
         │                   ┌─────────────────────────────────┐
         │                   │         REDIS CLUSTER           │
         │                   │  (Distributed Rate Limit State) │
         │                   │  - Lua scripts for atomicity    │
         │                   │  - Sliding window storage       │
         │                   │  - Token bucket state             │
         │                   └───────────┬─────────────────────┘
         │                                  │
         │                                  ▼
         │                   ┌─────────────────────────────────┐
         │                   │      POSTGRESQL (Config)        │
         │                   │  - API keys & metadata          │
         │                   │  - Subscription tiers           │
         │                   │  - Rate limit policies          │
         │                   └─────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                 APPLICATION SERVICES                             │
│  - Business API services                                        │
│  - Each instance connects to shared Redis                       │
│  - Consistent rate limit enforcement                            │
└─────────────────────────────────────────────────────────────────┘

                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   MONITORING STACK                               │
│  Prometheus ←→ Node Exporter ←→ Rate Limiter Metrics           │
│  Grafana Dashboard for visualization                          │
└─────────────────────────────────────────────────────────────────┘
```

## Technology Stack

| Layer | Technology | Reason |
|-------|-----------|--------|
| API | FastAPI | Async, type-safe, auto docs |
| Rate Limit Store | Redis | High-performance, atomic Lua scripts |
| Configuration DB | PostgreSQL | Relational, ACID for config data |
| Gateway | Nginx | Production-grade reverse proxy |
| Metrics | Prometheus + Grafana | Industry standard monitoring |
| Load Testing | Locust | Realistic distributed testing |
| Containerization | Docker + Docker Compose | Reproducible deployments |
| Orchestration | GitHub Actions | CI/CD pipeline |

## Core Features

### Rate Limiting Algorithms

1. **Sliding Window Log** - Precise but storage-intensive
2. **Sliding Window Counter** - Balanced accuracy & performance
3. **Token Bucket** - Smooth burst handling
4. **Fixed Window** - Most performant for simple use cases

### Distributed Rate Limiting

- Redis-backed shared state across instances
- Atomic operations via Lua scripts
- Automatic failover and reconnection
- Graceful degradation modes (fail-open/fail-closed)

### Policy Management

- Per-IP, per-user, per-API-key limits
- Subscription tier support (Free/Pro/Enterprise)
- Endpoint-specific limits
- Configurable time windows

## Testing & Quality

- **Unit Tests**: Each algorithm verified independently
- **Integration Tests**: Multi-instance coordination
- **Load Tests**: Up to 10K+ RPS with realistic patterns
- **Failure Tests**: Redis outage scenarios

## Quick Start

```bash
# Clone and start
git clone <repo-url>
cd distributed-rate-limiter
docker compose up --build

# API runs at http://localhost:8000
# Metrics at http://localhost:9090
# Grafana at http://localhost:3000
```

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | /api/v1/keys | Create API key |
| GET | /api/v1/keys | List API keys |
| DELETE | /api/v1/keys/{id} | Delete API key |
| POST | /api/v1/limits/check | Check rate limit |
| GET | /api/v1/health | Health check |
| GET | /api/v1/metrics | Prometheus metrics |

## Design for Interviews

This project demonstrates:
- Distributed systems fundamentals
- CAP theorem trade-offs
- Concurrency control
- Fault tolerance patterns
- Monitoring and observability
- Production-ready practices

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for deep dive.