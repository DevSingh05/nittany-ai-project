# Architecture

```
browser ──► frontend (Next.js, :3000) ──► backend (FastAPI, :8000) ──► Claude API
                                                │
                                                └──► data/ + ml/ (datasets, models)
```

- `frontend/`: a single-page flow (landing → documents → questions → results → packet). Strings are in `lib/i18n.ts` (EN/ES), API types in `lib/types.ts`, and offline fixtures in `lib/mock.ts` (used only in an offline demo build with `NEXT_PUBLIC_USE_MOCKS=true`; a normal build shows an error and a retry when a request fails).
- `backend/app/schemas.py`: the API contract.
- `backend/app/rules/`: the deterministic Medicaid and SNAP rules, each with a citation. `POST /api/evaluate`.
- `backend/app/ai/extract.py`: Claude vision document extraction. `POST /api/documents/extract`.
- `backend/app/ai/interview.py`: Claude interviewer that never decides eligibility. `POST /api/interview`.
- `backend/app/services/packet.py`: fpdf2 PDF proof packet, EN/ES. `POST /api/packet`.
- `backend/app/demo/`: demo personas. `GET /api/personas`.
- `backend/app/ai/llm.py`: the only place that talks to Claude.
