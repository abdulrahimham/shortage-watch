import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import requests

orange_book_url = "https://www.fda.gov/media/76860/download?attachment"
raw_data_folder = Path(__file__).resolve().parent.parent / "data" / "raw"
request_headers = {"User-Agent": "shortage-watch research project (github.com/abdulrahimham/shortage-watch)"}


def download_orange_book():
    response = requests.get(orange_book_url, headers=request_headers, timeout=120)
    response.raise_for_status()
    if not response.content.startswith(b"PK"):
        raise RuntimeError("FDA did not send a zip file. Download it in your browser instead (see instructions).")

    raw_data_folder.mkdir(parents=True, exist_ok=True)
    zip_path = raw_data_folder / f"orange_book_{date.today().isoformat()}.zip"
    zip_path.write_bytes(response.content)
    print(f"Saved Orange Book to {zip_path} ({len(response.content) / 1_000_000:.1f} MB)")
    return zip_path


def load_products_table(zip_path):
    with zipfile.ZipFile(zip_path) as orange_book_zip:
        print(f"Files inside: {orange_book_zip.namelist()}")
        products_file_name = next(
            name for name in orange_book_zip.namelist() if name.lower().endswith("products.txt")
        )
        with orange_book_zip.open(products_file_name) as products_file:
            products_table = pd.read_csv(products_file, sep="~", dtype=str, encoding="latin-1")
    return products_table


def print_first_look(products_table):
    print(f"\nRows: {len(products_table)}")
    print(f"\nColumns: {list(products_table.columns)}")
    print("\nFirst 3 rows:")
    print(products_table.head(3).to_string())
    if "Type" in products_table.columns:
        print("\nProduct types:")
        print(products_table["Type"].value_counts())


if __name__ == "__main__":
    orange_book_zip_path = download_orange_book()
    products = load_products_table(orange_book_zip_path)
    print_first_look(products)
