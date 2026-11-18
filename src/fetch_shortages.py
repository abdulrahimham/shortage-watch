"""Download every record from the openFDA drug shortages API and save a dated raw snapshot."""

import json
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd
import requests

shortages_api_url = "https://api.fda.gov/drug/shortages.json"
records_per_request = 1000  # the most openFDA allows in one request
raw_data_folder = Path(__file__).resolve().parent.parent / "data" / "raw"


def fetch_all_shortage_records():
    all_records = []
    records_to_skip = 0
    total_records = None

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
            last_updated = response_json["meta"].get("last_updated", "unknown")
            print(f"openFDA reports {total_records} records (last updated {last_updated})")

        page_records = response_json.get("results", [])
        if not page_records:
            break

        all_records.extend(page_records)
        records_to_skip += len(page_records)
        print(f"Downloaded {len(all_records)} of {total_records}")

    return all_records


def save_snapshot(all_records):
    raw_data_folder.mkdir(parents=True, exist_ok=True)
    snapshot_path = raw_data_folder / f"shortages_{date.today().isoformat()}.json"
    with open(snapshot_path, "w") as snapshot_file:
        json.dump(all_records, snapshot_file, indent=2)
    print(f"\nSaved snapshot to {snapshot_path}")


def print_first_look(all_records):
    print(f"\nTotal records: {len(all_records)}")

    field_counts = Counter(field for record in all_records for field in record.keys())
    print("\nFields (and how many records have each one):")
    for field_name, record_count in field_counts.most_common():
        print(f"  {field_name}: {record_count}")

    status_counts = Counter(record.get("status", "missing") for record in all_records)
    print("\nStatus values:")
    for status_value, record_count in status_counts.most_common():
        print(f"  {status_value}: {record_count}")

    raw_posting_dates = [record.get("initial_posting_date") for record in all_records]
    print(f"\nExample raw posting dates: {raw_posting_dates[:3]}")
    posting_dates = pd.to_datetime(pd.Series(raw_posting_dates), format="%m/%d/%Y", errors="coerce")
    print(f"Earliest posting date: {posting_dates.min()}")
    print(f"Latest posting date: {posting_dates.max()}")
    print(f"Dates that failed to parse: {posting_dates.isna().sum()}")


if __name__ == "__main__":
    shortage_records = fetch_all_shortage_records()
    save_snapshot(shortage_records)
    print_first_look(shortage_records)
