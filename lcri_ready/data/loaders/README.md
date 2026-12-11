# Real service line datasets

Registry: `lcri_ready/data/datasets.json`. Mapping code: `socrata.py`. Downloads are cached under
`lcri_ready/data/cache/` (never committed). Pre-fetch with:

    python -m lcri_ready.data.loaders.download norfolk-va-lcri-inventory

## City of Norfolk, Virginia LCRI inventory (id `norfolk-va-lcri-inventory`)

- Portal page: https://data.norfolk.gov/d/62wx-9fci
- API: https://data.norfolk.gov/resource/62wx-9fci.json (Socrata SODA). Schema read from https://data.norfolk.gov/api/views/62wx-9fci
- Publisher: City of Norfolk Department of Utilities. 71,279 rows when verified on 2026-12-11.
- License: the dataset metadata states none (licenseId is null). Treat it as official open data and confirm terms with the City before redistributing. Attribute the City of Norfolk.
- This is a Virginia system. We found no Pennsylvania per-line bulk file. Philadelphia publishes a map lookup only (OpenDataPhilly "PWD Water Service Lines App" has no downloadable table).

| Our field | Source column | Rule |
|---|---|---|
| line_id | inventoryid | required, duplicates rejected |
| address | address | text |
| utility_side | utilmaterial | Lead, Galvanized Requiring Replacement, Non-Lead, Unknown. Any other value rejects the row |
| customer_side | custmaterial | same mapping |
| install_year | utilinstalldate, else custinstalldate | year of the date |
| verified | utilverified and custverified | true only when both are true |
| source | dataset id, utilsource, custsource | records how each side was determined |
| year_built | none | not in the source, left empty |
| is_school_or_childcare | none | buildingtype has no school value, left false |

Rows that cannot be mapped are returned in `unmapped` with a reason. Nothing is guessed. Many Norfolk
classifications come from a predictive model or an installation date after the lead ban. The load response
reports the count of each determination source in `determined_by`.
