"""Download every record from the openFDA drug shortages API and save a compressed snapshot named by FDA's update date."""

import gzip
import json
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd
import requests

shortages_api_url = "https://api.fda.gov/drug/shortages.json"
records_per_request = 1000
raw_data_folder = Path(__file__).resolve().parent.parent / "data" / "raw"


def get_all_shortage_records():
    all_records = []
    records_to_skip = 0
    total_records = None
    fda_update_date = None

    while total_records is None or records_to_skip < total_records:
        response = requests.get(
            shortages_api_url,
            params={"limit": records_per_request, "skip": records_to_skip},
            timeout=60,
        )
        response.raise_for_status()
        response_json = response.json()

        if total_records is None:
            total_records = response_json["meta"]["results"]["total"]
            fda_update_date = response_json["meta"].get("last_updated")
            print(f"openFDA reports {total_records} records (last updated {fda_update_date})")

        page_records = response_json.get("results", [])
        if not page_records:
            break

        all_records.extend(page_records)
        records_to_skip += len(page_records)
        print(f"Downloaded {len(all_records)} of {total_records}")

    return all_records, fda_update_date


def choose_snapshot_date(fda_update_date):
    try:
        return date.fromisoformat(fda_update_date)
    except (TypeError, ValueError):
        print(f"Could not read FDA's update date ({fda_update_date}), using today's date instead")
        return date.today()


def save_snapshot(all_records, snapshot_date):
    raw_data_folder.mkdir(parents=True, exist_ok=True)
    snapshot_path = raw_data_folder / f"shortages_{snapshot_date.isoformat()}.json.gz"
    if snapshot_path.exists():
        print(f"\nReplacing existing snapshot for {snapshot_date}")

    sorted_records = sorted(all_records, key=lambda record: json.dumps(record, sort_keys=True))
    snapshot_bytes = json.dumps(sorted_records, sort_keys=True).encode("utf-8")

    with open(snapshot_path, "wb") as raw_file:
        with gzip.GzipFile(filename="", fileobj=raw_file, mode="wb", mtime=0) as gzip_file:
            gzip_file.write(snapshot_bytes)
    print(f"Saved compressed snapshot to {snapshot_path}")


def print_first_look(all_records):
    print(f"\nTotal records: {len(all_records)}")

    status_counts = Counter(record.get("status", "missing") for record in all_records)
    print("\nStatus values:")
    for status_value, record_count in status_counts.most_common():
        print(f"  {status_value}: {record_count}")

    posting_dates = pd.to_datetime(
        pd.Series([record.get("initial_posting_date") for record in all_records]),
        format="%m/%d/%Y",
        errors="coerce",
    )
    print(f"\nLatest posting date: {posting_dates.max()}")
    print(f"Dates that failed to parse: {posting_dates.isna().sum()}")


if __name__ == "__main__":
    shortage_records, fda_update_date = get_all_shortage_records()
    snapshot_date = choose_snapshot_date(fda_update_date)
    save_snapshot(shortage_records, snapshot_date)
    print_first_look(shortage_records)
