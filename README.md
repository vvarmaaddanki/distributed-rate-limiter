# Distributed Rate Limiter

A production-ready distributed API rate limiting service built with FastAPI, demonstrating distributed systems fundamentals and production-grade engineering.

**Author:** [A V VARMA](https://github.com/vvarmaaddanki) — Open Source Contributor | Building Production-Ready Developer Tools

## 🚀 Live Demo

**Deployed at:** https://distributed-rate-limiter.up.railway.app

### Quick Test

```bash
curl https://distributed-rate-limiter.up.railway.app/api/v1/health
```

## 🏗 Architecture Overview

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
│   │  - Sliding Window Log   │   │
│   │  - Sliding Window Ctr   │   │
│   │  - Token Bucket         │   │
│   │  - Fixed Window         │   │
│   └─────────────────────────┘   │
└─────────────────────────────────┘
```

## ⚡ Rate Limiting Algorithms

| Algorithm | Accuracy | Performance | Use Case |
|-----------|----------|-------------|----------|
| **Sliding Window Log** | Highest | Lower | Precise limits required |
| **Sliding Window Counter** | High | Medium | Balanced approach |
| **Token Bucket** | Medium | High | Smooth burst handling |
| **Fixed Window** | Lowest | Highest | Simple rate limiting |

## 🛠 Technology Stack

| Layer | Technology |
|-------|-----------|
| **API Framework** | FastAPI (Python 3.11+) |
| **Rate Limiting Store** | In-memory with atomic operations |
| **API Gateway** | Nginx |
| **Monitoring** | Prometheus metrics |
| **Containerization** | Docker & Docker Compose |
| **Testing** | Pytest with coverage |
| **CI/CD** | GitHub Actions |

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/health` | Health check |
| `POST` | `/api/v1/limits/check` | Check rate limit |
| `GET` | `/api/v1/metrics` | Prometheus metrics |
| `POST` | `/api/v1/keys` | Create API key (dev only) |

## 💡 Usage Examples

### Health Check
```bash
curl https://distributed-rate-limiter.up.railway.app/api/v1/health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "algorithm": "sliding_window_log"
}
```

### Check Rate Limit
```bash
curl -X POST https://distributed-rate-limiter.up.railway.app/api/v1/limits/check \
  -H "Content-Type: application/json" \
  -d '{"key": "user123", "max_requests": 5, "window_seconds": 60}'
```

### Prometheus Metrics
```bash
curl https://distributed-rate-limiter.up.railway.app/api/v1/metrics
```

## 🔧 Local Development

```bash
# Clone and install dependencies
git clone https://github.com/vvarmaaddanki/distributed-rate-limiter.git
cd distributed-rate-limiter
pip install -r requirements.txt

# Run locally
uvicorn app.main:app --reload --port 8000
```

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

## 📊 Project Metrics

- **Test Coverage:** 90%+
- **API Response Time:** <50ms (local)
- **Algorithms Implemented:** 4
- **Lines of Code:** ~2,500
- **Architecture Docs:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## 🎯 Design Interview Insights

This project demonstrates:
- **Distributed Systems Fundamentals** — CAP theorem trade-offs, consistency vs availability
- **Concurrency Control** — Thread-safe in-memory state management
- **Graceful Degradation** — Health checks, fallback modes, circuit breaker patterns
- **Production-Grade Monitoring** — Prometheus metrics, structured logging, health endpoints
- **API Design** — RESTful conventions, OpenAPI/Swagger documentation

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for deep dive on design decisions.

## 📚 Related Projects

- [Queue Live](https://github.com/vvarmaaddanki/queue-live) — Real-time queue management with WebSockets
- [AI Code Review Agent](https://github.com/vvarmaaddanki/ai-autonomous-code-review-agent) — LLM-powered code analysis
- [Open Source Contributions](https://github.com/vvarmaaddanki) — Temporal, Dalgo PRs

## 🤝 Contributing

Issues and PRs welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## 📜 License

MIT — Built for learning and production use.

---

**Built with ❤️ by [A V VARMA](https://github.com/vvarmaaddanki) | [LinkedIn](https://linkedin.com/in/vvarmaaddanki) | [Email](mailto:varmakbm9@gmail.com)**
