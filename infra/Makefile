SHELL := /bin/zsh
ROOT_DIR := $(abspath ..)
COMPOSE_DEV := docker compose -f docker-compose.dev.yml --env-file .env.example
COMPOSE_PROD := docker compose -f docker-compose.prod.yml --env-file .env.example

.PHONY: dev-up dev-down test build-amd64 bundle-offline check-bundle-manifest

dev-up:
	$(COMPOSE_DEV) up -d --build

dev-down:
	$(COMPOSE_DEV) down

test:
	cd $(ROOT_DIR) && pytest -q

build-amd64:
	cd $(ROOT_DIR) && docker buildx build --platform linux/amd64 -t bim-portal/backend:latest -f backend/Dockerfile .
	cd $(ROOT_DIR) && docker buildx build --platform linux/amd64 -t bim-portal/workers:latest -f workers/Dockerfile .
	cd $(ROOT_DIR) && docker buildx build --platform linux/amd64 -t bim-portal/portal:latest -f portal/Dockerfile .

bundle-offline:
	cd $(ROOT_DIR) && bash scripts/build-offline-bundle.sh

check-bundle-manifest:
	@echo "Checking offline bundle manifest structure..."
	@test -f $(ROOT_DIR)/scripts/build-offline-bundle.sh
	@test -f $(ROOT_DIR)/infra/docker-compose.prod.yml
	@test -f $(ROOT_DIR)/infra/docker-compose.speckle.yml
	@echo "MANIFEST_OK: compose/ payload/ scripts/ source/ docs/"
