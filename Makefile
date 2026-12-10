.PHONY: setup check-env migrate seed dev demo test eval

setup:
	python3 -m pip install -r requirements.txt

check-env:
	set -a; [ ! -f .env ] || . ./.env; set +a; python3 scripts/check_env.py

migrate:
	@echo "Migrations are not available until Phase 1."

seed:
	python3 scripts/seed_demo_data.py

dev:
	python3 -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000

demo:
	python3 -m uvicorn backend.app.main:app --host 0.0.0.0 --port $${PORT:-10000}

test:
	python3 -m unittest discover -s backend/tests

eval:
	python3 -m backend.app.eval.runner
