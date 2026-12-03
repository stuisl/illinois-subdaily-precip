# Illinois Sub-Daily Precipitation Records

Python code used in *Spatial Analysis of Sub-Daily Precipitation Extremes in Illinois*
(Tuisl, Ford, and Lincoln, Illinois State Water Survey). The code processes hourly
precipitation data from three station networks and finds the largest rainfall totals at
each station for 17 durations (1, 2, 3, 4, 5, 6, 9, 12, 15, 18, 24, 30, 36, 42, 48, 60,
and 72 hours).

| Network | Source |
|---|---|
| NWS Cooperative Observer Program (COOP) | NCEI hourly precipitation data |
| ISWS Illinois Climate Network (ICN) | Illinois State Water Survey |
| ASOS/AWOS | Iowa Environmental Mesonet (IEM) |

## Scripts

Each script below matches a row of Supplemental Table S1 in the paper.

| Network | Script (Table S1) | File | Purpose |
|---|---|---|---|
| COOP | Bulk-NCEI-Data | `coop/bulk_ncei_data.py` | Reads bulk NCEI hourly files, combines them, and exports a CSV for each station by ID |
| COOP | Calc-Subdaily-Records | `coop/calc_subdaily_records.py` | Removes missing values (999.99), finds flagged accumulation periods, finds rolling-window totals for all durations |
| COOP | Summarize-Records | `coop/summarize_records.py` | Combines all station results, applies the Manual Edits Log, adds station metadata |
| ICN | Bulk-ISWS-Data | `icn/bulk_isws_data.py` | Reads every station CSV from the ICN archive and reports the number found |
| ICN | Cleaning-Data | `icn/cleaning_data.py` | Standardizes column names, removes duplicate timestamps and isolated spikes, marks hours with no report as missing |
| ICN | Calc-Extremes | `icn/calc_extremes.py` | Rolling sums for all 17 durations with the 75% completeness rule |
| ICN | Summarize-Records | `icn/summarize_records.py` | Finds the highest values for each duration |
| ASOS | Cleaning-Data | `asos/cleaning_data.py` | Converts trace to 0.001 in, removes missing (M) and negative values, converts times to CST |
| ASOS | Convert-Hourly | `asos/convert_hourly.py` | Converts running one-hour totals into one total per hour |
| ASOS | Screening-Values | `asos/screening_values.py` | Removes isolated hourly values above 3 in |
| ASOS | Locate-Events | `asos/locate_events.py` | Rolling sums for all 17 durations with the 75% rule; keeps the top three separate events per station |

Shared rules live in `settings.py` (durations and thresholds) and `common.py` (spike
screen and rolling-window search), so all networks use the same checks.

## Quality control rules

- Missing-value codes (999.99 in COOP, 9999 in ICN, "M" in ASOS) are removed, never counted as rain.
- Trace reports are set to 0.001 in.
- An hour above 3.0 in with no rain in the hour before and after is removed as a gauge error.
- Hours with no report stay missing. A duration total only counts if at least 75% of its hours have data (18 of 24 hours for a 24-hour total).
- For each result, the number of missing hours inside the window and in the 6 hours before it is reported, so record candidates can be checked for sufficient data before the reading.
- The ICN Big Bend station (BBC) is excluded (see `icn/bulk_isws_data.py`).
- COOP accumulation periods (one total reported for several hours) are left out of the hourly series and listed for review, with their length in hours. A reviewed accumulation total replaces a duration total only for durations at least as long as the accumulation and only when it is larger. Every such edit is listed in `data/coop_manual_edits_log.csv`, with the original value, corrected value, and reason.
- Five COOP stations in the bulk download that are outside Illinois (132069, 134381, 135842, 231283, 237460) are not ranked.

## Requirements

Python 3.10 or newer.

```
pip install -r requirements.txt
```

## How to run

Run each command from this folder.

```
python run_coop.py --step all --bulk path/to/ncei_bulk_files   # COOP, all three steps
python run_coop.py                                              # COOP summary only, from data/
python run_icn.py  --input path/to/ICN_RAW.zip         --output output/icn
python run_asos.py --input path/to/asos_folder         --output output/asos --source-tz UTC
```

To check that everything is installed and working, build the small sample files and run
the checks:

```
python tests/make_sample_data.py
python tests/check_pipelines.py
```

## Outputs

| File | Contents |
|---|---|
| `*_station_maxima.csv` / `ASOS_all_events.csv` | Largest totals for every station and duration |
| `*_top_by_duration.csv` | Top 15 values for each duration across all stations, ranked |
| `*_station_log.csv` | Period of record, share of hours with data, and spikes removed for each station |

## Data

- `data/coop_subdaily_records/`: output of Calc-Subdaily-Records for each COOP station
  (largest total per duration). Running `run_coop.py` on these files with
  `data/coop_manual_edits_log.csv` reproduces the COOP results used in the paper.
- `data/coop_manual_edits_log.csv`: every COOP accumulation-period correction, one row
  per station and duration, with the original value, corrected value, and reason.

Raw hourly data are not included. They can be downloaded from:

- COOP: NCEI hourly precipitation data, https://www.ncei.noaa.gov/maps/hourly/
- ICN: Illinois State Water Survey (available on request)
- ASOS/AWOS: Iowa Environmental Mesonet, https://mesonet.agron.iastate.edu/request/download.phtml (columns `station`, `valid`, `p01i`)

`data/coop_station_metadata.csv` lists COOP station names and coordinates from the NCEI
Historical Observing Metadata Repository (HOMR) and GHCN-Daily station list.

## How to cite

See `CITATION.cff`, or cite as:

> Tuisl, S., Ford, T., & Lincoln, W. S. (2026). *Illinois sub-daily precipitation records* (Version 1.0.0) [Computer software]. https://doi.org/10.5281/zenodo.24802178

## Authors

- Sophia Tuisl, Illinois State Water Survey
- Trent Ford, Illinois State Water Survey
- W. Scott Lincoln, National Weather Service Chicago (original COOP processing scripts, adapted in `coop/`)

## License

MIT License. See `LICENSE`.

## Expert review

The code ranks every value; candidate records were then reviewed by T. Ford and
W. S. Lincoln (paper, Sections 4.3 and 4.4). Values rejected in that review, which still
appear in the raw code output, include:

- ASOS/AWOS values far above every nearby gauge (for example BLV and SQI).
- COOP 118781 (Vandalia) and 113109 (Flora 5 NW) accumulation totals (marked REMOVED in
  `data/coop_manual_edits_log.csv`).
- ICN Bondville, 6 November 2009: the same total (7.13 in) at every duration from 2 to
  48 hours.
