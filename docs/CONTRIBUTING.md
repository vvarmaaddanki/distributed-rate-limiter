# Contributing Guidelines

**This project was created and built entirely by the developer.** Contributions welcome for enhancements and bug fixes.

## Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](https://www.contributor-covenant.org/version/2/0/code_of_conduct/). By participating, you are expected to uphold this code.

## Development Setup

### Prerequisites

- Python 3.12+ (developed by the developer)
- Docker & Docker Compose
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/distributed-rate-limiter.git
cd distributed-rate-limiter

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Start services
docker compose up -d
```

## Development Workflow

### Branch Naming

Use descriptive branch names:
- `feature/add-new-algorithm` - New feature
- `fix/calculate-accuracy-bug` - Bug fix
- `docs/update-api-reference` - Documentation
- `refactor/cleanup-middleware` - Code refactor
- `test/add-algorithm-tests` - Test coverage

### Commit Messages

Use conventional commits:
```
feat(algorithm): add sliding window counter

Add new sliding window counter implementation with atomic Lua scripts.

Fixes #42
```

Types:
- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation
- `style:` - Formatting, missing semicolons, etc.
- `refactor:` - Code change that neither fixes a bug nor adds a feature
- `test:` - Adding missing tests
- `chore:` - Changes to build process or auxiliary tools

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run unit tests only
pytest tests/unit/ -v

# Run integration tests
pytest tests/integration/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run benchmarks
pytest tests/performance/benchmark_algorithms.py -v -s
```

## Code Style

### Format with Black

```bash
black app/ tests/
```

### Sort imports with isort

```bash
isort app/ tests/
```

### Linting with flake8

```bash
flake8 app/ tests/ --max-line-length=100
```

### Type checking with mypy

```bash
mypy app/ --ignore-missing-imports
```

## Pull Request Process

1. **Fork the repository** and create your branch from `main`
2. **Add tests** for any new functionality
3. **Ensure all tests pass** (`pytest tests/`)
4. **Update documentation** if needed
5. **Follow the commit message guidelines**
6. **Submit your pull request**

### PR Checklist

- [ ] Tests written/updated
- [ ] All tests pass
- [ ] Code formatted with Black
- [ ] Linting checks pass
- [ ] Type checks pass
- [ ] Documentation updated
- [ ] CHANGELOG updated (if applicable)

## Project Structure

```
distributed-rate-limiter/
├── app/                      # Application code
│   ├── api/                 # Pydantic schemas
│   ├── core/                # Core configuration and algorithms
│   ├── integrations/        # External service integrations
│   ├── middleware/          # FastAPI middleware
│   ├── metrics/             # Prometheus metrics
│   ├── models/              # SQLAlchemy models
│   ├── routes/              # API route handlers
│   └── main.py              # Application entry point
├── tests/                   # Test suite
│   ├── unit/                # Unit tests
│   ├── integration/         # Integration tests
│   └── performance/           # Performance benchmarks
├── docs/                    # Documentation
├── .github/                 # GitHub workflows
├── docker-compose.yml       # Docker configuration
├── requirements.txt         # Python dependencies
└── README.md               # Project overview
```

## Reporting Issues

When reporting issues, please include:

1. **Description**: Clear explanation of the issue
2. **Steps to reproduce**: Minimal, complete example
3. **Expected behavior**: What should happen
4. **Actual behavior**: What actually happens
5. **Environment**: OS, Python version, Docker version
6. **Logs**: Relevant error messages or stack traces

## Questions?

Feel free to open an issue with the "question" label for help or clarification.

## License

By contributing to this project, you agree that your contributions will be licensed under the MIT License.