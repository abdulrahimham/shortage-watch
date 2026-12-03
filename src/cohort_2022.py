import re

import pandas as pd

from match_orange_book import load_latest_shortage_records, load_orange_book_products, shortage_statuses, type_letters
from shortage_rate_by_manufacturers import group_company_count, print_shortage_rates

baseline_date = pd.Timestamp("2022-01-01")


def parse_approval_dates(approval_date_text):
    parsed_dates = pd.to_datetime(approval_date_text, format="%b %d, %Y", errors="coerce")
    approved_before_1982 = approval_date_text.str.startswith("Approved Prior", na=False)
    return parsed_dates.mask(approved_before_1982, pd.Timestamp("1981-12-31"))


def get_first_shortage_date_per_drug(shortage_records, orange_book_products):
    drugs_per_application = {}
    for application_type, application_number, ingredient, route in zip(
        orange_book_products["Appl_Type"],
        orange_book_products["Appl_No"],
        orange_book_products["Ingredient"],
        orange_book_products["DF;Route"],
    ):
        drugs_per_application.setdefault((application_type, application_number), set()).add((ingredient, route))

    first_shortage_dates = {}
    for record in shortage_records:
        if record.get("status") not in shortage_statuses:
            continue
        posting_date = pd.to_datetime(record.get("initial_posting_date"), format="%m/%d/%Y", errors="coerce")
        if pd.isna(posting_date):
            continue
        for application_number in record.get("openfda", {}).get("application_number", []):
            match = re.fullmatch(r"(ANDA|NDA)(\d+)", application_number)
            if match is None:
                continue
            prefix, digits = match.groups()
            for drug_key in drugs_per_application.get((type_letters[prefix], digits.zfill(6)), set()):
                if drug_key not in first_shortage_dates or posting_date < first_shortage_dates[drug_key]:
                    first_shortage_dates[drug_key] = posting_date
    return first_shortage_dates


def build_baseline_table(orange_book_products, include_discontinued):
    products_at_baseline = orange_book_products[orange_book_products["approval_date"] < baseline_date]
    if not include_discontinued:
        products_at_baseline = products_at_baseline[products_at_baseline["Type"].isin(["RX", "OTC"])]
    drug_groups = products_at_baseline.groupby(["Ingredient", "DF;Route"])
    baseline_table = drug_groups["Applicant"].nunique().rename("company_count").to_frame()
    has_generic_approval = drug_groups["Appl_Type"].apply(lambda application_types: (application_types == "A").any())
    baseline_table["market_type"] = has_generic_approval.map({True: "has generics", False: "brand only"})
    return baseline_table.reset_index()


if __name__ == "__main__":
    shortage_records = load_latest_shortage_records()
    orange_book_products = load_orange_book_products()
    orange_book_products["approval_date"] = parse_approval_dates(orange_book_products["Approval_Date"])
    print(f"Approval dates that failed to parse: {orange_book_products['approval_date'].isna().sum()}")

    first_shortage_dates = get_first_shortage_date_per_drug(shortage_records, orange_book_products)

    count_versions = [
        ("LOW COUNT (approvals still active today)", False),
        ("HIGH COUNT (including approvals discontinued since)", True),
    ]
    for version_name, include_discontinued in count_versions:
        baseline_table = build_baseline_table(orange_book_products, include_discontinued)
        drug_keys = list(zip(baseline_table["Ingredient"], baseline_table["DF;Route"]))
        first_dates = [first_shortage_dates.get(drug_key) for drug_key in drug_keys]
        baseline_table["already_short"] = [pd.notna(first_date) and first_date < baseline_date for first_date in first_dates]
        baseline_table["in_shortage"] = [pd.notna(first_date) and first_date >= baseline_date for first_date in first_dates]

        cohort = baseline_table[~baseline_table["already_short"]].copy()
        cohort["company_group"] = cohort["company_count"].apply(group_company_count)

        print(f"\n{'=' * 60}\n{version_name}")
        print(f"Drugs with an approval before 2022: {len(baseline_table)}")
        print(f"Left out, already in shortage before 2022: {baseline_table['already_short'].sum()}")
        print(f"Cohort: {len(cohort)} drugs, {cohort['in_shortage'].sum()} went into shortage after Jan 1, 2022")

        print_shortage_rates(cohort, "ALL DRUGS")
        print_shortage_rates(cohort[cohort["market_type"] == "has generics"], "HAS GENERICS")
