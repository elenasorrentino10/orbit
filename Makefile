up:
	docker compose up -d --build
	docker compose exec n8n n8n import:workflow --separate --input=/workflows
	@echo "n8n: http://localhost:5678   outbox: http://localhost:8000"

down:
	docker compose down

test:
	python -m pytest -q

demo-data:
	python -m orbit.demo --today 2026-11-30 --out data/demo

core:
	ORBIT_TODAY=2026-11-30 uvicorn orbit.api:create_app --factory --port 8000

.PHONY: up down test demo-data core
