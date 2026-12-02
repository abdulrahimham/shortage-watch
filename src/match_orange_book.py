"""Match FDA shortage records to the Orange Book by application number."""

import gzip
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

raw_data_folder = Path(__file__).resolve().parent.parent / "data" / "raw"
type_letters = {"ANDA": "A", "NDA": "N", "BLA": "B"}
group_priority = ["matched in Orange Book", "NDA/ANDA not in Orange Book", "biologic (BLA)", "other format"]


def load_latest_shortage_records():
    latest_snapshot = sorted(raw_data_folder.glob("shortages_*.json.gz"))[-1]
    print(f"Shortage snapshot: {latest_snapshot.name}")
    return json.load(gzip.open(latest_snapshot))


def load_orange_book_products():
    orange_book_zip_path = sorted(raw_data_folder.glob("orange_book_*.zip"))[-1]
    print(f"Orange Book file: {orange_book_zip_path.name}")
    with zipfile.ZipFile(orange_book_zip_path) as orange_book_zip:
        with orange_book_zip.open("products.txt") as products_file:
            return pd.read_csv(products_file, sep="~", dtype=str, encoding="latin-1")


def classify_record(record, orange_book_applications):
    application_numbers = record.get("openfda", {}).get("application_number", [])
    if not application_numbers:
        return "no application number"
    groups_found = set()
    for application_number in application_numbers:
        match = re.fullmatch(r"(ANDA|NDA|BLA)(\d+)", application_number)
        if match is None:
            groups_found.add("other format")
            continue
        prefix, digits = match.groups()
        if prefix == "BLA":
            groups_found.add("biologic (BLA)")
        elif (type_letters[prefix], digits.zfill(6)) in orange_book_applications:
            groups_found.add("matched in Orange Book")
        else:
            groups_found.add("NDA/ANDA not in Orange Book")
    return next(group for group in group_priority if group in groups_found)


def print_unmatched_drugs(shortage_records, record_groups):
    groups_per_drug = defaultdict(Counter)
    forms_per_drug = defaultdict(set)
    companies_per_drug = defaultdict(set)
    for record, group in zip(shortage_records, record_groups):
        drug_name = record["generic_name"]
        groups_per_drug[drug_name][group] += 1
        forms_per_drug[drug_name].add(record.get("dosage_form", "unknown"))
        companies_per_drug[drug_name].add(record.get("company_name", "unknown"))

    unmatched_drugs = sorted(
        drug_name for drug_name, groups in groups_per_drug.items() if "matched in Orange Book" not in groups
    )
    print(f"\nUnmatched drugs: {len(unmatched_drugs)}\n")
    for drug_name in unmatched_drugs:
        reasons = ", ".join(f"{group} ({count})" for group, count in groups_per_drug[drug_name].items())
        forms = ", ".join(sorted(forms_per_drug[drug_name]))
        print(f"{drug_name} | {forms} | {len(companies_per_drug[drug_name])} companies | {reasons}")


if __name__ == "__main__":
    shortage_records = load_latest_shortage_records()
    orange_book_products = load_orange_book_products()
    orange_book_applications = set(zip(orange_book_products["Appl_Type"], orange_book_products["Appl_No"]))

    record_groups = [classify_record(record, orange_book_applications) for record in shortage_records]
    print(f"\nShortage records: {len(shortage_records)}")
    for group, record_count in Counter(record_groups).most_common():
        print(f"  {group}: {record_count}")

    print_unmatched_drugs(shortage_records, record_groups)
