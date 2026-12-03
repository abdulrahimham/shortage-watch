import math
import re

from match_orange_book import (
    load_latest_shortage_records,
    load_orange_book_products,
    shortage_statuses,
    type_letters,
)

company_group_order = ["1", "2", "3", "4-5", "6+"]
active_types = ["RX", "OTC"]


def get_shortage_application_keys(shortage_records):
    application_keys = set()
    for record in shortage_records:
        if record.get("status") not in shortage_statuses:
            continue
        for application_number in record.get("openfda", {}).get("application_number", []):
            match = re.fullmatch(r"(ANDA|NDA)(\d+)", application_number)
            if match:
                prefix, digits = match.groups()
                application_keys.add((type_letters[prefix], digits.zfill(6)))
    return application_keys


def find_drugs_in_shortage(orange_book_products, shortage_application_keys):
    application_keys = zip(orange_book_products["Appl_Type"], orange_book_products["Appl_No"])
    is_shortage_row = [key in shortage_application_keys for key in application_keys]
    shortage_rows = orange_book_products[is_shortage_row]
    return set(zip(shortage_rows["Ingredient"], shortage_rows["DF;Route"]))


def build_drug_table(orange_book_products):
    active_products = orange_book_products[orange_book_products["Type"].isin(active_types)]
    drug_groups = active_products.groupby(["Ingredient", "DF;Route"])
    drug_table = drug_groups["Applicant"].nunique().rename("company_count").to_frame()
    has_generic_approval = drug_groups["Appl_Type"].apply(lambda application_types: (application_types == "A").any())
    drug_table["market_type"] = has_generic_approval.map({True: "has generics", False: "brand only"})
    return drug_table.reset_index()


def group_company_count(company_count):
    if company_count <= 3:
        return str(company_count)
    if company_count <= 5:
        return "4-5"
    return "6+"


def wilson_interval(shortage_count, drug_count, z_score=1.96):
    if drug_count == 0:
        return float("nan"), float("nan")
    observed_rate = shortage_count / drug_count
    denominator = 1 + z_score**2 / drug_count
    center = (observed_rate + z_score**2 / (2 * drug_count)) / denominator
    margin = (
        z_score
        * math.sqrt(observed_rate * (1 - observed_rate) / drug_count + z_score**2 / (4 * drug_count**2))
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def print_shortage_rates(drug_table, title):
    results = (
        drug_table.groupby("company_group")["in_shortage"]
        .agg(drugs="count", in_shortage="sum")
        .reindex(company_group_order)
        .fillna(0)
        .astype(int)
    )
    results["shortage_rate"] = results["in_shortage"] / results["drugs"].where(results["drugs"] > 0)
    intervals = [
        wilson_interval(shortage_count, drug_count)
        for shortage_count, drug_count in zip(results["in_shortage"], results["drugs"])
    ]
    results["range_low"] = [interval[0] for interval in intervals]
    results["range_high"] = [interval[1] for interval in intervals]
    percent_format = "{:.1%}".format
    print(f"\n{title}")
    print(
        results.to_string(
            formatters={"shortage_rate": percent_format, "range_low": percent_format, "range_high": percent_format}
        )
    )


if __name__ == "__main__":
    shortage_records = load_latest_shortage_records()
    orange_book_products = load_orange_book_products()

    shortage_application_keys = get_shortage_application_keys(shortage_records)
    drugs_in_shortage = find_drugs_in_shortage(orange_book_products, shortage_application_keys)

    drug_table = build_drug_table(orange_book_products)
    drug_keys = list(zip(drug_table["Ingredient"], drug_table["DF;Route"]))
    drug_table["in_shortage"] = [drug_key in drugs_in_shortage for drug_key in drug_keys]
    drug_table["company_group"] = drug_table["company_count"].apply(group_company_count)

    print(f"\nDrugs with an active approval: {len(drug_table)}")
    print(drug_table.groupby("market_type")["in_shortage"].agg(drugs="count", in_shortage="sum").to_string())

    print_shortage_rates(drug_table, "ALL DRUGS")
    for market_type in ["brand only", "has generics"]:
        print_shortage_rates(drug_table[drug_table["market_type"] == market_type], market_type.upper())
