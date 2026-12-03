"""
Run the COOP pipeline:
Bulk-NCEI-Data -> Calc-Subdaily-Records -> Summarize-Records

Usage (run all three steps from the NCEI bulk files):
    python run_coop.py --step all --bulk path/to/ncei_bulk_files --output output/coop

Or one step at a time:
    python run_coop.py --step split     --bulk path/to/ncei_bulk_files --output output/coop
    python run_coop.py --step calc      --output output/coop
    python run_coop.py --step summarize --records output/coop/records --output output/coop

Summarize only, from the station records included in this repository:
    python run_coop.py --step summarize

Folders inside --output:
    stations/   one NCEI file per station           (split)
    records/    COOP_<id>_subdaily_records.csv     (calc)
                COOP_<id>_accumulations.csv        (calc; candidates for the Manual Edits Log)
"""
import argparse
import glob
import os

import pandas as pd

from common import rank_by_duration
from coop.bulk_ncei_data import read_bulk_files, export_station_files
from coop.calc_subdaily_records import process_station
from coop.summarize_records import (read_station_files, station_maxima,
                                    apply_manual_edits, add_metadata)


def step_split(args):
    export_station_files(read_bulk_files(args.bulk, args.pattern), os.path.join(args.output, "stations"))


def step_calc(args):
    stations = os.path.join(args.output, "stations")
    records = os.path.join(args.output, "records")
    os.makedirs(records, exist_ok=True)
    files = sorted(glob.glob(os.path.join(stations, "COOP_*.csv")))
    print(f"Calculating sub-daily records for {len(files)} stations")
    all_acc = []
    for path in files:
        sid = os.path.splitext(os.path.basename(path))[0]
        try:
            maxima, acc = process_station(path)
            maxima.to_csv(os.path.join(records, f"{sid}_subdaily_records.csv"), index=False)
            acc.to_csv(os.path.join(records, f"{sid}_accumulations.csv"), index=False)
            all_acc.append(acc)
        except Exception as e:
            print(f"  {sid}: ERROR - {e}")
    if all_acc:
        acc = pd.concat(all_acc, ignore_index=True)
        acc.to_csv(os.path.join(args.output, "COOP_accumulations_for_review.csv"), index=False)
        n = (acc["Durations_it_could_raise"].fillna("") != "").sum()
        print(f"{len(acc)} accumulation periods listed; {n} could raise a duration total "
              f"(see COOP_accumulations_for_review.csv)")


def step_summarize(args):
    rows = []
    for station, source_file, df in read_station_files(args.records):
        try:
            rows.extend(station_maxima(station, source_file, df))
        except Exception as e:
            print(f"  {source_file}: skipped - {e}")
    if not rows:
        print("No results generated.")
        return
    results = pd.DataFrame(rows)
    if os.path.exists(args.edits):
        results = apply_manual_edits(results, args.edits)
    if os.path.exists(args.metadata):
        results = add_metadata(results, args.metadata)
    os.makedirs(args.output, exist_ok=True)
    results.to_csv(os.path.join(args.output, "COOP_station_maxima.csv"), index=False)
    rank_by_duration(results).to_csv(os.path.join(args.output, "COOP_top_by_duration.csv"), index=False)
    print(f"Done. Results saved to {args.output}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--step", choices=["split", "calc", "summarize", "all"], default="summarize")
    p.add_argument("--bulk", help="folder of NCEI bulk hourly precipitation CSV files")
    p.add_argument("--pattern", default="*.csv", help="file pattern for the bulk files")
    p.add_argument("--output", default=os.path.join("output", "coop"))
    p.add_argument("--records", default=None,
                   help="folder of COOP_<id>_subdaily_records files to summarize "
                        "(default: <output>/records after calc, else data/coop_subdaily_records)")
    p.add_argument("--edits", default=os.path.join("data", "coop_manual_edits_log.csv"))
    p.add_argument("--metadata", default=os.path.join("data", "coop_station_metadata.csv"))
    args = p.parse_args()

    if args.step in ("split", "all"):
        if not args.bulk:
            p.error("--bulk is required for the split step")
        step_split(args)
    if args.step in ("calc", "all"):
        step_calc(args)
    if args.step in ("summarize", "all"):
        if args.records is None:
            args.records = (os.path.join(args.output, "records") if args.step == "all"
                            else os.path.join("data", "coop_subdaily_records"))
        step_summarize(args)


if __name__ == "__main__":
    main()
