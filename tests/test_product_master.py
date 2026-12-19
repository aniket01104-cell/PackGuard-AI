import json
from backend.product_master import load_product_master, get_product

products = load_product_master()

print("Total products loaded:", len(products))

print("\nApproved product information:")

product = get_product("P2")

print(json.dumps(product, indent=4, ensure_ascii=False))