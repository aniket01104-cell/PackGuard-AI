import json
from pathlib import Path
from backend.vision import extract_artwork

ROOT = Path(__file__).resolve().parents[1]

image_path = (
    ROOT / "data" / "artworks"
    / "A01_Red_Vine_Face_Serum.png"
)

image_bytes = image_path.read_bytes()

result = extract_artwork(image_bytes)

print(json.dumps(result, indent=4, ensure_ascii=False))

print("\nResult type:", type(result))