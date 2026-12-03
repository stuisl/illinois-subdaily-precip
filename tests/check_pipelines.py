"""
Quick checks that the core rules behave as described in the paper.
Run from the repository folder:  python tests/check_pipelines.py
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import screen_spikes, top_events, min_hours          # noqa: E402
from asos.cleaning_data import clean_station_data                  # noqa: E402
from asos.convert_hourly import to_hourly                          # noqa: E402
from coop.calc_subdaily_records import (hourly_series, duration_maxima,  # noqa: E402
                                        accumulation_periods)

idx = pd.date_range("2020-01-01", periods=48, freq="h")

# 1. An isolated hour above 3 inches is removed; one inside a storm is kept
s = pd.Series(0.0, index=idx)
s.iloc[5] = 4.0
s.iloc[20:23] = [1.0, 3.5, 1.0]
screened, n = screen_spikes(s)
assert n == 1 and np.isnan(screened.iloc[5]) and screened.iloc[21] == 3.5

# 2. Missing hours are never counted as zero, and the 75% rule is applied
assert min_hours(24) == 18 and min_hours(1) == 1 and min_hours(5) == 4
s = pd.Series(np.nan, index=idx)
s.iloc[0:3] = 1.0                     # only 3 of 4 hours have data -> 4-hour total allowed
res = {r["Duration_hrs"]: r for r in top_events(s, "X")}
assert res[4]["Max_Precip_in"] == 3.0 and res[4]["Missing_hours_in_window"] == 1
assert 5 not in res or res[5]["Max_Precip_in"] != 3.0 or res[5]["Missing_hours_in_window"] <= 1

# 3. ASOS running totals are not double counted (three reports in one hour = one total)
raw = pd.DataFrame({"time": ["2020-05-14 10:13", "2020-05-14 10:33", "2020-05-14 10:53",
                             "2020-05-14 11:53"],
                    "precip": ["0.40", "0.90", "1.20", "T"]})
hourly, reset = to_hourly(clean_station_data(raw, source_tz="Etc/GMT+6"))
assert reset == {2020: 53}
assert abs(hourly.max() - 1.20) < 1e-9 and abs(hourly.sum() - 1.201) < 1e-9

# 4. COOP: accumulation periods are left out of the hourly series, and their span is
#    counted across days (a 15-day accumulation is not reported as 1 hour)
coop = pd.DataFrame({
    "STATION": "COOP:000001",
    "DATE": pd.to_datetime(["1990-01-01 01:00", "1990-01-01 02:00", "1990-01-17 00:00",
                            "1990-02-01 00:00", "1990-02-02 05:00"]),
    "HPCP": [0.0, 1.0, 999.99, 5.5, 999.99],
    "flag": ["g", "", "a", "A", "["]})
hourly = hourly_series(coop)
assert hourly.max() == 1.0
maxima = duration_maxima(hourly, "COOP:000001")
acc = accumulation_periods(coop, "COOP:000001", maxima.Precipitation.iloc[0])
assert len(acc) == 1 and acc.Span_hrs.iloc[0] == 361

print("All checks passed.")
