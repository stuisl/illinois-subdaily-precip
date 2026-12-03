"""
Convert-Hourly (ASOS)
Converts the running one-hour totals reported by each station into a single total for
each hour.

IEM's p01i is a RUNNING one-hour total that keeps adding up until it resets at the
station's routine hourly observation. Many stations report more than once per hour, so
adding every report together would count the same rain two or three times. Instead, the
largest p01i reported before each reset is kept as that hour's total.
"""
import pandas as pd


def reset_minute_by_year(df):
    """
    Estimate the minute of the routine hourly report (when p01i resets) for each year:
    the most common reporting minute. When several minutes are about equally common
    (stations reporting every 20 minutes), the latest of them closes the hour.
    """
    valid = df.dropna(subset=["precip"])
    minutes = {}
    for year, grp in valid.groupby(valid["time"].dt.year):
        counts = grp["time"].dt.minute.value_counts()
        top = counts[counts >= 0.5 * counts.max()]
        minutes[year] = int(top.index.max())
    return minutes


def to_hourly(df):
    """
    Return (hourly Series, reset minutes). Each hour runs from just after one routine
    report to the next, and is labeled by the clock hour it ends on. Hours with no valid
    report stay missing (NaN).
    """
    reset = reset_minute_by_year(df)
    if not reset:
        return None, reset
    offset = df["time"].dt.year.map(reset).fillna(0).astype(int)
    period_end = (df["time"] - pd.to_timedelta(offset + 1, unit="min")).dt.floor("h") \
        + pd.to_timedelta(offset + 1, unit="min") + pd.Timedelta(hours=1) - pd.Timedelta(minutes=1)
    hour_label = period_end.dt.round("h")
    hourly = df.assign(hour=hour_label).groupby("hour")["precip"].max()
    hourly = hourly.reindex(pd.date_range(hourly.index.min(), hourly.index.max(), freq="h"))
    return hourly, reset
