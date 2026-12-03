"""
Run the full ICN pipeline:
Bulk-ISWS-Data -> Cleaning-Data -> Calc-Extremes -> Summarize-Records

Usage:
    python run_icn.py --input path/to/RAW.zip --output output/icn
"""
import argparse
import os

import pandas as pd

from icn.bulk_isws_data import read_icn_zip
from icn.cleaning_data import clean_station
from icn.calc_extremes import calc_station_extremes
from icn.summarize_records import summarize


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", required=True, help="ICN zip archive of station CSVs")
    p.add_argument("--output", default=os.path.join("output", "icn"), help="output folder")
    args = p.parse_args()
    os.makedirs(args.output, exist_ok=True)

    all_results, log = [], []
    for station, raw in read_icn_zip(args.input).items():
        try:
            hourly, n_spikes = clean_station(raw, station)
            res = calc_station_extremes(hourly, station)
            all_results.extend(res)
            valid = hourly.dropna()
            log.append({"Station": station, "Status": "processed",
                        "First_valid_hour": valid.index.min(), "Last_valid_hour": valid.index.max(),
                        "Percent_hours_with_data": round(100 * len(valid) / max(len(hourly), 1), 1),
                        "Spikes_removed": n_spikes})
            print(f"  {station}: {len(valid):,} valid hours, {n_spikes} spikes removed")
        except Exception as e:
            log.append({"Station": station, "Status": f"error: {e}"})
            print(f"  {station}: ERROR - {e}")

    pd.DataFrame(log).to_csv(os.path.join(args.output, "ICN_station_log.csv"), index=False)
    if not all_results:
        print("No results generated.")
        return
    results, ranked = summarize(all_results)
    results.to_csv(os.path.join(args.output, "ICN_station_maxima.csv"), index=False)
    ranked.to_csv(os.path.join(args.output, "ICN_top_by_duration.csv"), index=False)
    print(f"Done. Results saved to {args.output}")


if __name__ == "__main__":
    main()
