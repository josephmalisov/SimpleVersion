.PHONY: help build test clean start stop logs deploy-agent

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Build all Docker images
	docker compose build

test: ## Run tests
	python -m pytest tests/ -v

test-local: ## Run local integration tests
	python scripts/test_local.py

lint: ## Run linting checks
	flake8 .
	black --check --diff .

format: ## Format code with black
	black .

start: ## Start all services
	docker compose up -d

stop: ## Stop all services
	docker compose down

logs: ## Show service logs
	docker compose logs -f

logs-manager: ## Show manager logs
	docker compose logs -f manager

logs-app: ## Show sample app logs
	docker compose logs -f sample-app

clean: ## Clean up containers and volumes
	docker compose down -v
	docker system prune -f

deploy-agent: ## Build deploy agent image
	docker build -t deploy-agent ./deploy_agent

test-manager: ## Test manager API
	curl -H "Authorization: Bearer dev-token-123" http://localhost:8001/

test-app: ## Test sample app
	curl http://localhost:8000/

setup: ## Initial setup
	@echo "Setting up migration system..."
	docker compose up -d manager
	@echo "Waiting for manager to start..."
	sleep 10
	@echo "Testing manager..."
	$(MAKE) test-manager
	@echo "Setup complete! Run 'make start' to start all services."

reset: ## Reset everything and start fresh
	$(MAKE) clean
	$(MAKE) setup
	$(MAKE) start 