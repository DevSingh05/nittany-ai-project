.PHONY: setup dev api web test lint

setup:            ## install everything
	cd backend && uv sync
	cd frontend && pnpm install

api:              ## run the API on :8000
	cd backend && uv run uvicorn app.main:app --reload --port 8000

web:              ## run the web app on :3000
	cd frontend && pnpm dev

dev:              ## run API + web together
	$(MAKE) -j2 api web

test:
	cd backend && uv run pytest -q
	cd frontend && pnpm test

lint:
	cd backend && uv run ruff check .
	cd frontend && pnpm lint
