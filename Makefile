.PHONY: up down reset test logs

up:
	docker compose up --build

down:
	docker compose down

reset: ## stop everything and delete all SQLite volumes
	docker compose down -v

test:
	docker compose build controller device-1
	docker compose run --rm --no-deps controller pytest -q
	docker compose run --rm --no-deps device-1 pytest -q

logs:
	docker compose logs -f controller
