"""
Calc-Subdaily-Records (COOP)
Removes missing values (999.99), finds flagged accumulation periods, and finds the
largest rolling-window totals for all 17 durations at one station.

Reconstructed from the outputs of the original script by W. Scott Lincoln (NWS
Chicago). On 44 stations with both input and original output available, it reproduces
every original value (731 of 731). Two changes from the original:

1. Accumulation period length. The original computed the length from the hour of day
   only, so a period spanning more than one day was reported as 24 hours or less
   (for example, a 15-day accumulation ending at 00:00 was reported as 1 hour). The
   length is now computed from the full start and end timestamps.
2. Ties. When the same maximum occurs at several times, the earliest end time is
   reported (totals are rounded to 0.01 inch before comparing).

NCEI measurement flags used:
    a / A   start / end of an accumulation period (total reported at A)
    [ / ]   start / end of a missing period
    { / }   start / end of a deleted period
    g       first value of a day (0.00)
    T       trace
COOP files list only hours with precipitation, so hours not listed are zero rain.
Accumulation totals cannot be assigned to any single hour, so they are left out of the
hourly series and reported separately for manual review.
"""
import pandas as pd

import settings

MISSING_VALUE = 999.99
EXCLUDE_FLAGS = {"a", "A", "[", "]", "{", "}"}


def read_station(path):
    df = pd.read_csv(path, dtype={"STATION": str, "Measurement Flag": str})
    df["DATE"] = pd.to_datetime(df["DATE"])
    df["flag"] = df["Measurement Flag"].fillna("").str.strip()
    return df


def hourly_series(df):
    """Hourly precipitation with missing, deleted, and accumulation hours left out (0)."""
    valid = df[~df["flag"].isin(EXCLUDE_FLAGS) & (df["HPCP"] < MISSING_VALUE - 1)]
    s = valid.groupby("DATE")["HPCP"].sum()
    index = pd.date_range(df["DATE"].min(), df["DATE"].max(), freq="h")
    return s.reindex(index, fill_value=0.0)


def duration_maxima(hourly, station):
    rows = []
    for dur in settings.DURATIONS:
        total = hourly.rolling(dur, min_periods=1).sum().round(2)
        rows.append({"Station": station, "Duration": dur,
                     "Precipitation": float(total.max()), "Date": total.idxmax()})
    return pd.DataFrame(rows)


def accumulation_periods(df, station, max_1hr):
    """
    List accumulation periods whose total is at least the station's largest 1-hour
    value, so they could hide a record. Span_hrs = hours from the 'a' report through the
    'A' report, counting both.
    """
    rows, start = [], None
    for r in df.itertuples():
        if r.flag == "a":
            start = r.DATE
        elif r.flag == "A" and start is not None:
            span = int((r.DATE - start) / pd.Timedelta(hours=1)) + 1
            if max_1hr <= r.HPCP < MISSING_VALUE - 1:
                rows.append({"Station": station, "Start": start, "End": r.DATE,
                             "Span_hrs": span, "Accumulation_in": r.HPCP})
            start = None
    return pd.DataFrame(rows, columns=["Station", "Start", "End", "Span_hrs", "Accumulation_in"])


def flag_affected_durations(acc, maxima):
    """
    For each accumulation, list the durations it could change: durations at least as
    long as the accumulation span where the accumulation total is larger than the
    script's value. These are the candidates for the Manual Edits Log.
    """
    if acc.empty:
        acc["Durations_it_could_raise"] = []
        return acc
    by_dur = maxima.set_index("Duration")["Precipitation"]
    acc = acc.copy()
    acc["Durations_it_could_raise"] = [
        ";".join(str(d) for d in settings.DURATIONS
                 if d >= a.Span_hrs and a.Accumulation_in > by_dur[d])
        for a in acc.itertuples()]
    return acc


def process_station(path):
    df = read_station(path)
    station = df["STATION"].iloc[0]
    maxima = duration_maxima(hourly_series(df), station)
    acc = accumulation_periods(df, station, maxima.loc[maxima.Duration == 1, "Precipitation"].iloc[0])
    return maxima, flag_affected_durations(acc, maxima)
