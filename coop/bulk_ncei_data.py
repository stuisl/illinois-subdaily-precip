"""
Bulk-NCEI-Data (COOP)
Reads hourly precipitation files downloaded from NCEI with several stations per file,
combines them, and exports one CSV per station, with the station number in the file name.

Adapted from Prepare_Bulk_NCEI_data.py by W. Scott Lincoln (NWS Chicago), 2024.

Input: NCEI hourly precipitation (DSI-3240 format) CSV files with the columns
STATION, STATION_NAME, ELEVATION, LATITUDE, LONGITUDE, DATE, HPCP, Measurement Flag.
"""
import glob
import os

import pandas as pd

DTYPES = {"STATION": str, "STATION_NAME": str, "ELEVATION": float, "LATITUDE": float,
          "LONGITUDE": float, "DATE": str, "HPCP": float, "Measurement Flag": str}
USECOLS = ["STATION", "STATION_NAME", "ELEVATION", "LATITUDE", "LONGITUDE", "DATE",
           "HPCP", "Measurement Flag"]
NA_VALUES = ["unknown", "Unknown", "NA", "N/A"]


def read_bulk_files(input_folder, pattern="*.csv"):
    files = sorted(glob.glob(os.path.join(input_folder, pattern)))
    print(f"Loading {len(files)} NCEI bulk files from {input_folder}")
    frames = [pd.read_csv(f, dtype=DTYPES, usecols=USECOLS, na_values=NA_VALUES,
                          keep_default_na=False) for f in files]
    if not frames:
        raise FileNotFoundError(f"no files matching {pattern} in {input_folder}")
    return pd.concat(frames, ignore_index=True)


def export_station_files(df, output_folder):
    """Write COOP_<id>.csv for each station; returns the number of stations."""
    os.makedirs(output_folder, exist_ok=True)
    df = df.drop_duplicates()
    n = 0
    for station, group in df.groupby("STATION"):
        name = station.replace(":", "_") + ".csv"
        group.sort_values("DATE").to_csv(os.path.join(output_folder, name), index=False)
        n += 1
    print(f"Exported {n} station files to {output_folder}")
    return n
