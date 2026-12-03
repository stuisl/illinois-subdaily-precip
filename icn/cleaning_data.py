"""
Cleaning-Data (ICN)
Standardizes column names, removes duplicate timestamps, removes isolated hourly spikes,
and marks hours with no report as missing (not zero).
"""
import numpy as np
import pandas as pd

from common import screen_spikes

PRECIP_COLUMNS = ["precipitation_in_", "precip_in_", "precip_in", "precipitation_in"]
TIME_COLUMNS = ["date_time_cst_", "date_time_cst", "datetime", "date_time"]


def clean_station(df, station):
    """Return an hourly precipitation Series (inches, Central Standard Time)."""
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()

    precip_col = next((c for c in PRECIP_COLUMNS if c in df.columns), None)
    time_col = next((c for c in TIME_COLUMNS if c in df.columns), None)
    if precip_col is None or time_col is None:
        raise ValueError(f"{station}: precipitation or time column not found "
                         f"(columns: {list(df.columns)})")

    precip = pd.to_numeric(df[precip_col], errors="coerce")
    precip[precip < 0] = np.nan                     # negative values are invalid
    times = pd.to_datetime(df[time_col], errors="coerce", format="mixed")

    s = (pd.Series(precip.values, index=times, name=station)
         .loc[lambda x: x.index.notna()])
    s = s[~s.index.duplicated(keep="first")].sort_index()   # duplicate timestamps

    # One value per hour; hours with no report stay missing (NaN), never zero
    s = s.resample("h").asfreq()

    s, n_spikes = screen_spikes(s)
    return s, n_spikes
