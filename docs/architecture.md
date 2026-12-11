# Architecture

```
browser ──► frontend (Next.js, :3000) ──► backend (FastAPI, :8000) ──► Claude API
                                                │
                                                └──► data/ + ml/ (datasets, models)
```

- `frontend/app/page.tsx`: placeholder UI, calls `POST /api/analyze`.
- `backend/app/main.py`: app, CORS, `/health`.
- `backend/app/routers/core.py`: placeholder feature endpoint. Real feature routes go in `backend/app/routers/`.
- `backend/app/llm.py`: the only place that talks to Claude.
- `backend/app/config.py`: settings from `.env`.

This gets updated once the idea is locked.
