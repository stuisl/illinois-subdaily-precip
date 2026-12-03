"""
Run the full ASOS pipeline:
Cleaning-Data -> Convert-Hourly -> Screening-Values -> Locate-Events

Usage:
    python run_asos.py --input path/to/asos_folder --output output/asos [--source-tz UTC]

--input is a folder with one IEM CSV per station (columns include 'valid' and 'p01i').
--source-tz is the time zone the files were downloaded in (IEM default: UTC).
"""
import argparse
import glob
import os

import pandas as pd

from asos.cleaning_data import read_station_file, clean_station_data
from asos.convert_hourly import to_hourly
from asos.screening_values import screen_spikes
from asos.locate_events import locate_station_events
from common import rank_by_duration


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", required=True, help="folder of IEM station CSV files")
    p.add_argument("--output", default=os.path.join("output", "asos"), help="output folder")
    p.add_argument("--source-tz", default="UTC", help="time zone of the downloaded timestamps")
    args = p.parse_args()
    os.makedirs(args.output, exist_ok=True)

    files = sorted(glob.glob(os.path.join(args.input, "*.csv")))
    print(f"Found {len(files)} station files in {args.input}")
    events, log = [], []
    for path in files:
        station = os.path.splitext(os.path.basename(path))[0]
        try:
            df = clean_station_data(read_station_file(path), args.source_tz)
            hourly, reset = to_hourly(df)
            if hourly is None or hourly.notna().sum() == 0:
                log.append({"Station": station, "Status": "no valid data"})
                continue
            hourly, n_spikes = screen_spikes(hourly)
            events.extend(locate_station_events(hourly, station))
            valid = hourly.dropna()
            log.append({"Station": station, "Status": "processed",
                        "First_valid_hour": valid.index.min(), "Last_valid_hour": valid.index.max(),
                        "Percent_hours_with_data": round(100 * len(valid) / len(hourly), 1),
                        "Spikes_removed": n_spikes,
                        "Reset_minutes_used": ";".join(f"{y}:{m:02d}" for y, m in sorted(reset.items()))})
            print(f"  {station}: {len(valid):,} valid hours, {n_spikes} spikes removed")
        except Exception as e:
            log.append({"Station": station, "Status": f"error: {e}"})
            print(f"  {station}: ERROR - {e}")

    pd.DataFrame(log).to_csv(os.path.join(args.output, "ASOS_station_log.csv"), index=False)
    if not events:
        print("No events found.")
        return
    events = pd.DataFrame(events)
    events.to_csv(os.path.join(args.output, "ASOS_all_events.csv"), index=False)
    rank_by_duration(events).to_csv(os.path.join(args.output, "ASOS_top_by_duration.csv"), index=False)
    print(f"Done. Results saved to {args.output}")


if __name__ == "__main__":
    main()
