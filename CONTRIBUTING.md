# Contributing Guidelines

Thank you for your interest in contributing to the Distributed Rate Limiter!

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Git

### Development Setup

```bash
# Fork and clone the repository
git clone https://github.com/YOUR_USERNAME/distributed-rate-limiter.git
cd distributed-rate-limiter

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -e .[dev]  # Install dev dependencies

# Run tests
pytest tests/ -v

# Run locally
uvicorn app.main:app --reload --port 8000
```

## 📝 Contribution Types

### Bug Reports
- Use the issue template
- Include steps to reproduce
- Include expected vs actual behavior
- Include environment details

### Feature Requests
- Describe the problem you're solving
- Propose a solution
- Consider backward compatibility

### Code Contributions
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Make your changes
4. Run tests: `pytest tests/ -v`
5. Run linting: `ruff check .` and `black --check .`
6. Commit with conventional commits: `git commit -m "feat: add new algorithm support"`
7. Push and create a Pull Request

## 🎯 Areas for Contribution

### High Priority
- [ ] Redis-backed storage implementation
- [ ] Database persistence layer (PostgreSQL)
- [ ] Rate limit analytics dashboard
- [ ] Additional algorithms (Leaky Window, Adaptive)

### Medium Priority
- [ ] Admin API for managing rate limit rules
- [ ] Webhook notifications for rate limit events
- [ ] Multi-region deployment support
- [ ] GraphQL API support

### Good First Issues
- [ ] Add more unit tests
- [ ] Improve documentation
- [ ] Add integration tests
- [ ] Performance benchmarking scripts

## 📋 Pull Request Process

1. **Update documentation** for any new features
2. **Add tests** for new functionality
3. **Ensure CI passes** (GitHub Actions)
4. **Keep PRs focused** - one feature per PR
5. **Write clear commit messages** using conventional commits

## 🏷️ Commit Message Convention

```
<type>(<scope>): <subject>

<body>

<footer>
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

Examples:
- `feat(limiter): add sliding window counter algorithm`
- `fix(api): handle empty request body in /check endpoint`
- `docs(readme): add local development instructions`

## 🧪 Testing Guidelines

- Write tests for all new features
- Maintain >90% test coverage
- Use descriptive test names: `test_rate_limiter_allows_requests_under_limit`
- Mock external dependencies

## 📄 Code Style

- Follow PEP 8
- Use type hints for all functions
- Maximum line length: 100 characters
- Use `black` for formatting
- Use `ruff` for linting

## 🔒 Security

- Never commit secrets or credentials
- Report security vulnerabilities privately
- Use `.env.example` for configuration templates

## 🤝 Code of Conduct

This project follows the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/). By participating, you agree to uphold this code.

## 📞 Getting Help

- Open an issue for questions
- Check existing issues before creating new ones
- Join discussions in PR comments

---

**Thank you for contributing!** Your efforts help make this project better for everyone.