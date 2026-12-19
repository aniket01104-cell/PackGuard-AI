import json
from pathlib import Path

from backend.vision import extract_artwork
from backend.product_master import get_product
from backend.validator import validate_artwork

ROOT = Path(__file__).resolve().parents[1]

image_path = (
    ROOT / "data" / "artworks"
    / "A02_Rosemary_Hair_Growth_Oil.png"
)

extracted = extract_artwork(image_path.read_bytes())

product = get_product("P2")

findings = validate_artwork(extracted, product)

print("Artwork:", image_path.name)
print("Product:", product["product_name"])

print("\nPrinted MRP:", extracted["mrp"])
print("Approved MRP:", product["mrp_inr"])

print("\nTotal findings:", len(findings))

print(json.dumps(findings, indent=4, ensure_ascii=False))