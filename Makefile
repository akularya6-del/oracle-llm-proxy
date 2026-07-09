.PHONY: up down build logs shell db-shell migrate migrate-down lint test clean reset

# Start all services
up:
	docker compose up -d

# Start in foreground (for development)
dev:
	docker compose up

# Stop all services
down:
	docker compose down

# Stop and remove volumes (full reset)
reset:
	docker compose down -v
	docker compose up -d

# Build images
build:
	docker compose build --no-cache

# View logs
logs:
	docker compose logs -f oracle-app

# Shell into app container
shell:
	docker compose exec oracle-app bash

# PostgreSQL shell
db-shell:
	docker compose exec postgres psql -U oracle -d oracle

# Run Alembic migrations
migrate:
	docker compose exec oracle-app alembic upgrade head

# Rollback one migration
migrate-down:
	docker compose exec oracle-app alembic downgrade -1

# Create new migration (usage: make migration NAME=add_something)
migration:
	docker compose exec oracle-app alembic revision --autogenerate -m "$(NAME)"

# Lint
lint:
	docker compose exec oracle-app ruff check oracle/ --fix
	docker compose exec oracle-app ruff format oracle/

# Type check
typecheck:
	docker compose exec oracle-app mypy oracle/

# Run tests
test:
	docker compose exec oracle-app pytest tests/ -v --tb=short

# Run tests with coverage
test-cov:
	docker compose exec oracle-app pytest tests/ -v --cov=oracle --cov-report=html

# Health check
health:
	curl -s http://localhost:8000/health | python3 -m json.tool

# Clean Python cache
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name ".pytest_cache" -delete
	find . -type d -name ".ruff_cache" -delete

# Oracle CLI shortcut (usage: make research Q="your query")
research:
	docker compose exec oracle-app oracle research "$(Q)"

# View session list
sessions:
	curl -s http://localhost:8000/api/sessions | python3 -m json.tool

# Install dev dependencies locally (for IDE support)
install-dev:
	cd backend && uv pip install -e ".[dev]"

.DEFAULT_GOAL := help
help:
	@echo "ORACLE V3.0 - Available commands:"
	@echo "  make up           Start all Docker services"
	@echo "  make dev          Start in foreground"
	@echo "  make down         Stop services"
	@echo "  make reset        Full reset (drops all data)"
	@echo "  make build        Rebuild Docker images"
	@echo "  make migrate      Run database migrations"
	@echo "  make shell        Shell into app container"
	@echo "  make db-shell     PostgreSQL shell"
	@echo "  make test         Run tests"
	@echo "  make lint         Lint and format code"
	@echo "  make research Q='query'  Start research session"
	@echo "  make health       Check API health"
