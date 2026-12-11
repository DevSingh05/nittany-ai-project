# Data

Raw data lives in `data/raw/` and is not committed. Log every dataset here.

| Dataset | Source URL | License | Downloaded by / date | Notes |
|---|---|---|---|---|
| ACS 2023 1-year PUMS, Pennsylvania persons (`data/raw/pums/psam_p42.csv`) | https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_ppa.zip | Public domain (U.S. Census Bureau) | agent:research, Dec 11 2026 | Issue #32. Used by `ml/student_snap_gap/run.py` (downloads if missing). |
| ACS 2023 1-year PUMS, Pennsylvania housing (`data/raw/pums/psam_h42.csv`) | https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_hpa.zip | Public domain (U.S. Census Bureau) | agent:research, Dec 11 2026 | Issue #32. `FS` (SNAP receipt) and `TYPEHUGQ`. |
| TIGER/Line 2023 PUMAs (2020 vintage), Pennsylvania (`data/raw/tiger/`) | https://www2.census.gov/geo/tiger/TIGER2023/PUMA/tl_2023_42_puma20.zip | Public domain (U.S. Census Bureau) | agent:research, Dec 11 2026 | Issue #32. Simplified to `backend/app/data/student_snap_gap.geojson`. Note the folder is `PUMA/`, not `PUMA20/`. |
