import gzip
import json
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd
import requests

shortages_api_url = "https://api.fda.gov/drug/shortages.json"
records_per_request = 1000  # the most openFDA allows in one request
raw_data_folder = Path(__file__).resolve().parent.parent / "data" / "raw"


def get_all_shortage_records():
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
    snapshot_path = raw_data_folder / f"shortages_{date.today().isoformat()}.json.gz"
    with gzip.open(snapshot_path, "wt", encoding="utf-8") as snapshot_file:
        json.dump(all_records, snapshot_file)
    print(f"\nSaved compressed snapshot to {snapshot_path}")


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
    shortage_records = get_all_shortage_records()
    save_snapshot(shortage_records)
    print_first_look(shortage_records)
