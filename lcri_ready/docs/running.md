# Running LCRI-Ready (prototype)

## Install and run

```
cd lcri_ready && python -m pip install -e .[dev]
cd ..
python -m uvicorn lcri_ready.api.main:app --port 8010
```

Run the uvicorn command from the repo root. Then open http://localhost:8010/ .

Tests: `cd lcri_ready && python -m pytest -q`

## Privacy

Uploaded inventories are processed in memory for one request. Nothing is written to disk, stored between
requests or logged. The page keeps the data in the browser tab only. Upload limit: 2 MB (about 20,000 lines).

## The page

1. **Load your inventory.** Upload a CSV (use "Download CSV template" for the columns) or load the synthetic
   sample. Rows that cannot be read are listed with the row number and reason; all other rows still load.
2. **Inventory summary.** Counts of lead, galvanized-requiring-replacement, non-lead and unknown lines, and the
   percent unknown. A line with a lead side counts as lead.
3. **Which unknown lines to inspect first.** A ranked table with a priority label (Inspect first, Inspect soon,
   Standard monitoring), the estimated chance of lead with its uncertainty range, and the main reasons.
   Download the ranking as CSV. The ranking is not a finding and no line is ever labelled safe.
4. **Compliance checklist.** Each requirement with a status (symbol plus text, not colour alone), due date,
   what to do and the citation. Change the "as of" date and update. Download as CSV.
5. **Things to keep in mind.** Caveats.

A yellow banner reads "Synthetic demo data. Not a real water system." whenever data is synthetic or any result
is a stub. A black "DEMO STUB" badge means the real engine or model was not connected and placeholder results
are shown (the API says `"stub": true`). Stub compliance rows are all "Rule not confirmed".

## CSV columns

| column | required | values |
|---|---|---|
| line_id | yes | unique text |
| address | yes | text |
| utility_side, customer_side | no | lead, galvanized_requiring_replacement, non_lead, unknown (blank = unknown). Also accepted: galvanized, grr, copper, plastic, pvc, pex |
| year_built, install_year | no | year 1700-2100 |
| verified | no | yes/no (physically verified) |
| is_school_or_childcare | no | yes/no |
| source | no | text |

## API

| endpoint | purpose |
|---|---|
| GET /api/lcri/health | liveness |
| GET /api/lcri/sample?n=200&seed=7 | synthetic inventory |
| GET /api/lcri/template.csv | CSV template |
| POST /api/lcri/inventory/validate | body: raw CSV (`Content-Type: text/csv`, optional query `pws_id`, `name`, `county`, `population_served`) or Inventory JSON. Returns `problems[]` per row |
| POST /api/lcri/risk | Inventory JSON -> scores, `stub` flag |
| POST /api/lcri/compliance | `{inventory, as_of?}` -> report, `stub` flag |
| POST /api/lcri/export/risk.csv, /export/findings.csv | CSV downloads |

Interactive API docs at http://localhost:8010/docs .

## How stubs work

`lcri_ready/api/adapters.py` calls the real `engine.evaluate`, `model.score` and
`model.make_synthetic_inventory`. Only if they raise `NotImplementedError` (or the generator does not exist yet)
does it return clearly labelled placeholder data. Any other error propagates.
