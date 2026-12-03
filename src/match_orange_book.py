import gzip
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd

raw_data_folder = Path(__file__).resolve().parent.parent / "data" / "raw"
type_letters = {"ANDA": "A", "NDA": "N", "BLA": "B"}
group_priority = ["matched in Orange Book", "NDA/ANDA not in Orange Book", "biologic (BLA)", "other format"]
shortage_statuses = {"Current", "Resolved"}  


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


def build_drug_summaries(shortage_records, record_groups):
    drug_summaries = {}
    for record, group in zip(shortage_records, record_groups):
        drug_name = record["generic_name"]
        summary = drug_summaries.setdefault(
            drug_name, {"groups": Counter(), "statuses": set(), "forms": set(), "companies": set()}
        )
        summary["groups"][group] += 1
        summary["statuses"].add(record.get("status", "missing"))
        summary["forms"].add(record.get("dosage_form", "unknown"))
        summary["companies"].add(record.get("company_name", "unknown"))
    return drug_summaries


if __name__ == "__main__":
    shortage_records = load_latest_shortage_records()
    orange_book_products = load_orange_book_products()
    orange_book_applications = set(zip(orange_book_products["Appl_Type"], orange_book_products["Appl_No"]))

    record_groups = [classify_record(record, orange_book_applications) for record in shortage_records]
    drug_summaries = build_drug_summaries(shortage_records, record_groups)

    shortage_drug_names = sorted(
        drug_name for drug_name, summary in drug_summaries.items() if summary["statuses"] & shortage_statuses
    )
    matched_shortage_drugs = [
        drug_name for drug_name in shortage_drug_names
        if "matched in Orange Book" in drug_summaries[drug_name]["groups"]
    ]
    unmatched_shortage_drugs = [
        drug_name for drug_name in shortage_drug_names if drug_name not in matched_shortage_drugs
    ]

    print(f"\nAll drugs on FDA's list: {len(drug_summaries)}")
    print(f"Drugs in shortage (at least one Current or Resolved record): {len(shortage_drug_names)}")
    print(
        f"Shortage drugs matched to the Orange Book: {len(matched_shortage_drugs)} of {len(shortage_drug_names)} "
        f"({len(matched_shortage_drugs) / len(shortage_drug_names):.0%})"
    )

    print(f"\nUnmatched shortage drugs: {len(unmatched_shortage_drugs)}\n")
    for drug_name in unmatched_shortage_drugs:
        summary = drug_summaries[drug_name]
        reasons = ", ".join(f"{group} ({count})" for group, count in summary["groups"].items())
        print(
            f"{drug_name} | {', '.join(sorted(summary['forms']))} | "
            f"{len(summary['companies'])} companies | {', '.join(sorted(summary['statuses']))} | {reasons}"
        )
