# CoverageKeeper: build plan

**One line:** Pennsylvanians photograph their DHS letter and paystubs. CoverageKeeper says whether they're exempt, compliant or at risk under the new Medicaid and SNAP work requirements, and builds their proof packet. Background: [ideas.md](../research/ideas.md) and issue #4.

## Principle: the LLM never decides eligibility

```
photos/PDFs ──► /api/documents/extract (Claude vision) ──┐
                                                         ├─► Facts ──► /api/evaluate (Python rules, cited) ──► results
chat ────────► /api/interview (Claude asks for missing) ─┘                                           │
                                                                                                     ▼
                                                              /api/packet (PDF: verdict, checklist, deadlines, evidence)
```

- `backend/app/schemas.py` is **the contract**. If you change it, post on the Message Board.
- `/api/evaluate` is pure code with a citation on every rule. It's unit-tested, and the tests cover the demo personas.
- Each Claude endpoint has a `DEMO_MODE=true` path that returns realistic canned output, so the demo and the video work without an API key or network.

## Endpoints and owners

| Endpoint | Files | Issue |
|---|---|---|
| `POST /api/evaluate` | `backend/app/rules/*`, `backend/tests/test_rules.py` | Rules engine |
| `POST /api/documents/extract`, `POST /api/interview`, `POST /api/packet`, `GET /api/personas` | `backend/app/ai/extract.py`, `interview.py`, `packet.py`, `demo/*`, `frontend/public/demo-docs/*` | AI layer |
| Web UI | `frontend/**` except `public/demo-docs` | Frontend |
| Submission write-up, video script, pitch | `docs/submission/*` | Submission |

Only the lead edits `backend/app/api/coverage.py`, `schemas.py`, `main.py` and `pyproject.toml`. Each owner implements a function in their own module, and the lead wires it in when merging. (Owners may also edit the single route body for their endpoint in `coverage.py`. Keep that to a one-line call into your module.)

## Branches

- Integration branch: `coveragekeeper/prototype`
- Feature branches: `coveragekeeper/<issue>-<slug>`, with a PR into `coveragekeeper/prototype`
- `main` gets the prototype after we submit.

## Demo personas (the video uses these)

1. **Maria, 34, Altoona. Gig worker.** Cleaning and delivery jobs through an app, about 62 hr/month, about $1,150/month (two sample paystubs). She fails the 80-hour test but passes the income test (≥ 80 × federal minimum wage = $580). → **Compliant**, with paystub evidence.
2. **James, 51, Lock Haven. Caregiver** for his mother, who has dementia. No paid work. → **Exempt** (caregiver of a person with a disability). Needs a doctor's statement, and CoverageKeeper drafts the request.
3. **Priya, 22, Penn State Altoona student.** Half-time enrollment, 10 hr/month at a campus job. → **Compliant through school enrollment**, *but* the enrollment letter has to be submitted. Also flags a possible SNAP student exemption.
