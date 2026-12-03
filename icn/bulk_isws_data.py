"""
Bulk-ISWS-Data (ICN)
Reads every station CSV from the ICN zip archive and reports how many stations were found.
"""
import os
import zipfile

import pandas as pd

# Stations removed from the analysis, by file name (without .csv), lower case.
# Big Bend (BBC) consistently produced values far above nearby stations, including
# 10.61 inches in a single hour, and was removed (see paper, Section 4).
EXCLUDED_STATIONS = {"bbc", "big bend"}

MISSING_CODES = [9999, 9999.99, -9999, "NaN", "NA", ""]


def read_icn_zip(zip_path):
    """Return {station_name: raw DataFrame} for every station CSV in the archive."""
    stations = {}
    with zipfile.ZipFile(zip_path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        print(f"Found {len(names)} station files in {os.path.basename(zip_path)}")
        for name in names:
            station = os.path.splitext(os.path.basename(name))[0]
            if station.lower() in EXCLUDED_STATIONS:
                print(f"  {station}: excluded (see EXCLUDED_STATIONS)")
                continue
            with z.open(name) as f:
                stations[station] = pd.read_csv(f, dtype=str, na_values=MISSING_CODES,
                                                keep_default_na=True)
    print(f"Stations kept for processing: {len(stations)}")
    return stations
