import json
from io import BytesIO
from pathlib import Path

from PIL import Image
from backend.vision import verify_small_mrp

ROOT = Path(__file__).resolve().parents[1]

image_path = (
    ROOT / "data" / "artworks"
    / "A11_Red_Vine_Face_Serum.png"
)

image = Image.open(image_path)

# Isolate the MRP declaration
cropped = image.crop((665, 332, 725, 349))

# Enlarge the cropped region
cropped = cropped.resize(
    (720, 204),
    Image.Resampling.LANCZOS
)

cropped.show()

buffer = BytesIO()
cropped.save(buffer, format="PNG")

result = verify_small_mrp(buffer.getvalue())

print(json.dumps(
    result,
    indent=4,
    ensure_ascii=False
))