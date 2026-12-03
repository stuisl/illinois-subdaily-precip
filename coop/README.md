# COOP processing

The COOP steps are adapted from the original scripts by W. Scott Lincoln (National
Weather Service Chicago).

| Step | File | Notes |
|---|---|---|
| Bulk-NCEI-Data | `bulk_ncei_data.py` | Adapted from `Prepare_Bulk_NCEI_data.py` (2024). Folder paths are now set when the script is run. |
| Calc-Subdaily-Records | `calc_subdaily_records.py` | Rebuilt from the original script's outputs; reproduces all 731 original values checked at 44 stations. Accumulation lengths are now counted across days (see the file header). |
| Summarize-Records | `summarize_records.py` | Combines the station results, applies the Manual Edits Log, and adds station metadata. |

Run all three with `python run_coop.py --step all --bulk <folder of NCEI files>`.

## Data in this repository

- `data/coop_subdaily_records/`: the original Calc-Subdaily-Records output for all 164
  stations (March 2025). Accumulation periods listed at the end of these files used the
  original same-day length calculation and are ignored by `summarize_records.py`.
- `data/coop_manual_edits_log.csv`: the Manual Edits Log, one row per station and
  duration. `Accumulation_span_hrs` and `Status` were added after the length fix:
  - `OK`: the accumulation length was checked against the NCEI station file.
  - `REMOVED`: the accumulation lasted longer than this duration, so it cannot be
    assigned to it. These rows are skipped.
  - `CHECK`: the length could not be checked yet. Re-run Calc-Subdaily-Records on all
    stations and compare with `COOP_accumulations_for_review.csv`.
