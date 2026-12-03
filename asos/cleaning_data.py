"""
Cleaning-Data (ASOS)
Converts trace (T) reports to 0.001 inches, removes missing (M) and negative values, and
converts timestamps to Central Standard Time (CST, UTC-6, no daylight saving shift).

Input files come from the Iowa Environmental Mesonet (IEM) ASOS download, one CSV per
station, with at least the columns: valid (timestamp) and p01i (precipitation).
"""
import numpy as np
import pandas as pd

import settings

REPORT_TZ = "Etc/GMT+6"   # Central Standard Time year-round


def read_station_file(path):
    """Read one IEM station file and standardize its column names."""
    df = pd.read_csv(path, dtype=str, comment="#")
    df.columns = df.columns.str.strip().str.lower()
    rename = {}
    for col in df.columns:
        if col in ("valid", "timestamp", "time", "date"):
            rename[col] = "time"
        elif col in ("p01i", "precip", "precipitation"):
            rename[col] = "precip"
    df = df.rename(columns=rename)
    missing = {"time", "precip"} - set(df.columns)
    if missing:
        raise ValueError(f"missing columns {missing}")
    return df[["time", "precip"]]


def clean_station_data(df, source_tz="UTC"):
    """
    source_tz is the time zone the 'valid' column was downloaded in. IEM downloads are
    in UTC unless another zone was chosen.
    """
    df = df.copy()
    p = df["precip"].astype(str).str.strip().str.upper()
    p = p.replace({"T": str(settings.TRACE_VALUE), "TRACE": str(settings.TRACE_VALUE),
                   "M": np.nan, "": np.nan, "NAN": np.nan})
    df["precip"] = pd.to_numeric(p, errors="coerce")
    df.loc[df["precip"] < 0, "precip"] = np.nan

    df["time"] = pd.to_datetime(df["time"], errors="coerce")
    df = df.dropna(subset=["time"])
    if df["time"].dt.tz is None:
        df["time"] = df["time"].dt.tz_localize(source_tz, nonexistent="NaT", ambiguous="NaT")
    df["time"] = df["time"].dt.tz_convert(REPORT_TZ).dt.tz_localize(None)
    df = df.dropna(subset=["time"])
    return df.drop_duplicates(subset="time", keep="last").sort_values("time")
