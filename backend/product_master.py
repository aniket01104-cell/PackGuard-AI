import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MASTER_PATH = ROOT / "data" / "product_master.csv"


def load_product_master():
    """Load approved product information from the CSV."""

    products = {}

    with open(MASTER_PATH, encoding="utf-8-sig", newline="") as file:

        reader = csv.DictReader(file)

        for row in reader:

            product_code = row["product_code"]

            products[product_code] = {
                "product_code": product_code,
                "product_name": row["product_name"],
                "variant": row["variant"],
                "net_quantity": row["net_quantity"],
                "mrp_inr": float(row["mrp_inr"]),
                "ingredients": [
                    item.strip()
                    for item in row["ingredients_in_order"].split(";")
                ],
                "approved_claims": [
                    item.strip()
                    for item in row["approved_claims"].split(";")
                ]
            }

    return products


def get_product(product_code):
    """Retrieve approved information for a specific product."""

    products = load_product_master()

    return products.get(product_code)