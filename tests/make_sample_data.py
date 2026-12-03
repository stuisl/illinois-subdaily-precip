"""Build small synthetic input files to check that every pipeline runs end to end."""
import os
import zipfile

import numpy as np
import pandas as pd

OUT = os.path.join(os.path.dirname(__file__), "sample_data")


def icn():
    os.makedirs(OUT, exist_ok=True)
    t = pd.date_range("2010-07-20", periods=24 * 10, freq="h")
    p = np.zeros(len(t))
    p[100:106] = [0.5, 1.2, 2.0, 1.1, 0.6, 0.2]   # a 5.6-inch storm
    p[50] = 4.0                                    # isolated spike, should be removed
    df = pd.DataFrame({"Station": "frp", "Date_Time_CST_": t, "Precipitation_in_": p})
    df.loc[150:160, "Precipitation_in_"] = 9999      # missing data code
    df = df.drop(index=range(170, 175))               # hours with no report
    bbc = df.assign(Station="bbc")
    with zipfile.ZipFile(os.path.join(OUT, "icn_sample.zip"), "w") as z:
        z.writestr("frp.csv", df.to_csv(index=False))
        z.writestr("bbc.csv", bbc.to_csv(index=False))


def asos():
    folder = os.path.join(OUT, "asos")
    os.makedirs(folder, exist_ok=True)
    # Reports every 20 minutes (:13, :33, :53), routine report at :53, times in UTC.
    rows = []
    for h in pd.date_range("2020-05-14 00:00", periods=12, freq="h"):
        hourly_rain = 1.5 if h.hour in (4, 5) else 0.0
        running = 0.0
        for minute, share in [(13, 1 / 3), (33, 1 / 3), (53, 1 / 3)]:
            running += hourly_rain * share
            rows.append({"station": "ARR", "valid": h + pd.Timedelta(minutes=minute),
                         "p01i": f"{running:.2f}" if running > 0 else "0.00"})
    rows.append({"station": "ARR", "valid": pd.Timestamp("2020-05-14 09:53"), "p01i": "T"})
    pd.DataFrame(rows).to_csv(os.path.join(folder, "ARR.csv"), index=False)


def coop():
    folder = os.path.join(OUT, "coop")
    os.makedirs(folder, exist_ok=True)
    rows = []
    for dur, val in [(1, 3.1), (2, 5.0), (3, 999.99), (3, 6.2), (6, 8.34)]:
        rows.append({"duration": dur, "precipitation": val, "date": "1957-06-15 03:00"})
    pd.DataFrame(rows).to_csv(os.path.join(folder, "COOP_110510_subdaily_records.csv"), index=False)


if __name__ == "__main__":
    icn(); asos(); coop()
    print(f"Sample data written to {OUT}")
