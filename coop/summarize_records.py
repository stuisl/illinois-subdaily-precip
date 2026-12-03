"""
Summarize-Records (COOP)
Aggregates all station results, applies the manual edits from the Manual Edits Log, and
matches each station to its metadata (name, latitude, longitude).

Input: one file per station named COOP_<stationID>_*.csv / .xlsx / .xls, produced by
Calc-Subdaily-Records, with the columns: duration, precipitation, date.
"""
import os

import pandas as pd

import settings

MISSING_CODE_LIMIT = 900   # 999.99 is the COOP missing-value code

# Stations in the bulk download that are outside Illinois; they are not ranked
OUT_OF_STATE = {"132069", "134381", "135842", "231283", "237460"}


def read_station_files(input_folder):
    files = sorted(f for f in os.listdir(input_folder)
                   if f.startswith("COOP_") and "subdaily_records" in f
                   and f.lower().endswith((".csv", ".xlsx", ".xls")))
    print(f"Found {len(files)} COOP station files in {input_folder}")
    for f in files:
        path = os.path.join(input_folder, f)
        df = pd.read_csv(path) if f.lower().endswith(".csv") else pd.read_excel(path)
        df.columns = df.columns.str.strip().str.lower()
        # Older output files list accumulation periods under a header row at the end
        # of the file. Those rows are not duration totals, so they are dropped here;
        # accumulations enter the results only through the Manual Edits Log.
        marker = df["station"].astype(str).str.startswith("**")
        if marker.any():
            df = df.loc[: marker.idxmax() - 1]
        station = f.split("_")[1]
        if station in OUT_OF_STATE:
            print(f"  {station}: outside Illinois, skipped")
            continue
        yield station, f, df


def station_maxima(station, source_file, df):
    """Largest valid total for each duration at one station."""
    needed = {"precipitation", "duration", "date"}
    if not needed.issubset(df.columns):
        raise ValueError(f"missing columns {needed - set(df.columns)}")
    df = df.assign(precipitation=pd.to_numeric(df["precipitation"], errors="coerce"),
                   duration=pd.to_numeric(df["duration"], errors="coerce"))
    valid = df[(df["precipitation"] > 0) & (df["precipitation"] < MISSING_CODE_LIMIT)]
    rows = []
    for dur in settings.DURATIONS:
        d = valid[valid["duration"] == dur]
        if d.empty:
            continue
        top = d.loc[d["precipitation"].idxmax()]
        rows.append({"Station": station,
                     "Duration_hrs": dur,
                     "Max_Precip_in": round(float(top["precipitation"]), 2),
                     "Date": pd.to_datetime(top["date"]).strftime("%Y-%m-%d %H:%M"),
                     "Source_file": source_file})
    return rows


def apply_manual_edits(results, edits_path):
    """
    Apply the Manual Edits Log. Each row gives an accumulation total for one station and
    duration. Rows whose Status starts with REMOVED are skipped. An edit only replaces the
    script's value when the accumulation total is larger. The script's value is kept in
    Original_in.
    Log columns: Station, Duration_hrs, Original_in, Corrected_in, Accumulation_span_hrs,
    Status, Corrected_date, Reason, ...
    """
    edits = pd.read_csv(edits_path, dtype={"Station": str})
    if "Status" in edits.columns:
        skipped = edits["Status"].fillna("").str.startswith("REMOVED")
        print(f"Skipping {int(skipped.sum())} edits marked REMOVED in the log")
        edits = edits[~skipped]
    results = results.copy()
    results["Original_in"] = pd.NA
    results["Edit_reason"] = pd.NA
    applied = 0
    for e in edits.itertuples():
        m = ((results["Station"] == e.Station) & (results["Duration_hrs"] == e.Duration_hrs)
             & (results["Max_Precip_in"] < e.Corrected_in))
        if not m.any():
            continue
        results.loc[m, "Original_in"] = results.loc[m, "Max_Precip_in"]
        results.loc[m, "Max_Precip_in"] = e.Corrected_in
        if isinstance(e.Corrected_date, str) and e.Corrected_date:
            results.loc[m, "Date"] = e.Corrected_date
        results.loc[m, "Edit_reason"] = e.Reason
        applied += 1
    print(f"Applied {applied} manual edits")
    return results


def add_metadata(results, metadata_path):
    meta = pd.read_csv(metadata_path, dtype={"Station": str})
    return results.merge(meta, on="Station", how="left")
