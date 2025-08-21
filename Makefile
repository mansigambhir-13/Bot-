# Makefile for Clothing Try-On Bot Docker Operations

.PHONY: help build up down restart logs shell clean init test

# Default target
help:
	@echo "Clothing Try-On Bot - Docker Commands"
	@echo ""
	@echo "Usage:"
	@echo "  make build          Build all Docker images"
	@echo "  make up             Start all services"
	@echo "  make down           Stop all services"
	@echo "  make restart        Restart all services"
	@echo "  make logs           View logs from all services"
	@echo "  make logs-app       View logs from main app"
	@echo "  make shell          Open shell in main app container"
	@echo "  make clean          Remove all containers and volumes"
	@echo "  make init           Initialize with sample data"
	@echo "  make test           Run tests in container"

# Build all images
build:
	docker-compose build

# Start all services
up:
	docker-compose up -d

# Stop all services
down:
	docker-compose down

# Restart all services
restart: down up

# View logs from all services
logs:
	docker-compose logs -f

# View logs from specific services
logs-app:
	docker-compose logs -f main-app

logs-mcp:
	docker-compose logs -f mcp-server

logs-webhook:
	docker-compose logs -f razorpay-webhook

# Open shell in main app container
shell:
	docker-compose exec main-app bash

shell-mcp:
	docker-compose exec mcp-server bash

# Clean up everything
clean:
	docker-compose down -v
	docker system prune -f

# Initialize database with sample data
init:
	docker-compose run --rm main-app python scripts/populate_clothes_simple.py

# Run tests
test:
	docker-compose run --rm main-app pytest tests/

# Development commands
dev-up:
	docker-compose up

dev-build:
	docker-compose build --no-cache

# Production commands
prod-up:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

prod-down:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml down

# Database commands
db-shell:
	docker-compose exec mongodb mongosh Onestep

redis-cli:
	docker-compose exec redis redis-cli

# Backup commands
backup-db:
	docker-compose exec mongodb mongodump --out /data/backup
	docker cp clothing-bot-mongodb:/data/backup ./backup-mongodb-$$(date +%Y%m%d-%H%M%S)

backup-redis:
	docker-compose exec redis redis-cli SAVE
	docker cp clothing-bot-redis:/data/dump.rdb ./backup-redis-$$(date +%Y%m%d-%H%M%S).rdb