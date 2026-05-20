.PHONY: help dev seed seed-reset test test-unit test-coverage lint typecheck check migrate up down

help: ## Exibe este menu de ajuda
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

dev: ## Inicia o servidor de desenvolvimento com hot-reload (porta 8000)
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

up: ## Sobe PostgreSQL e Redis via Docker Compose
	docker-compose up -d postgres redis

down: ## Para e remove os containers Docker
	docker-compose down

migrate: ## Aplica as migrações do banco (alembic upgrade head)
	alembic upgrade head

seed: ## Popula o banco com 50 pacientes e dados mockados
	python -m app.scripts.seed

seed-reset: ## Limpa e repopula o banco do zero
	python -m app.scripts.seed --reset

test: ## Executa todos os testes com cobertura
	pytest tests/ -v

test-unit: ## Executa apenas testes unitários (sem banco/LLM)
	pytest tests/unit/ -v --no-cov

test-coverage: ## Gera relatório de cobertura HTML em htmlcov/
	pytest tests/ --cov=app --cov-report=html --cov-report=term-missing

lint: ## Verifica e formata o código (ruff)
	ruff check app/ tests/
	ruff format app/ tests/

typecheck: ## Verifica tipos estáticos (mypy)
	mypy app/

check: lint typecheck ## Executa lint + typecheck
