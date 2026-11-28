COMPOSE = docker compose --env-file .env -f docker/docker-compose.yml

.PHONY: help up down ps logs psql reset lint

help:
	@echo "make up     - démarre le profil core (PostgreSQL + MinIO)"
	@echo "make down   - arrête les services (les données sont conservées)"
	@echo "make ps     - état des conteneurs"
	@echo "make logs   - logs en continu"
	@echo "make psql   - shell SQL sur retail_dwh"
	@echo "make reset  - SUPPRIME tous les volumes et recrée tout"
	@echo "make lint   - ruff sur le code Python"

up:
	$(COMPOSE) --profile core up -d

down:
	$(COMPOSE) --profile core down

ps:
	$(COMPOSE) --profile core ps -a

logs:
	$(COMPOSE) --profile core logs -f

psql:
	docker exec -it retail_postgres sh -c 'psql -U "$$POSTGRES_USER" -d retail_dwh'

reset:
	$(COMPOSE) --profile core down -v
	$(COMPOSE) --profile core up -d

lint:
	ruff check src tests
