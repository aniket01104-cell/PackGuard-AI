import csv
import json
import time
from pathlib import Path

from backend.vision import extract_artwork
from backend.product_master import get_product
from backend.validator import validate_artwork

ROOT = Path(__file__).resolve().parents[1]

ARTWORK_DIR = ROOT / "data" / "artworks"
OUTPUT_DIR = ROOT / "output"
CACHE_DIR = OUTPUT_DIR / "extraction_cache"

PRODUCT_MAPPING = {
    "A01": "P1",
    "A02": "P2",
    "A03": "P3",
    "A04": "P7",
    "A05": "P8",
    "A06": "P4",
    "A07": "P3",
    "A08": "P6",
    "A09": "P2",
    "A10": "P5",
    "A11": "P1",
    "A12": "P8"
}


def process_batch():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    failed = []
    processed = 0

    artwork_files = sorted(ARTWORK_DIR.glob("*.png"))

    for image_path in artwork_files:

        # Exclude revised artwork from the required CSV
        if "_v2_" in image_path.name:
            continue

        artwork_id = image_path.stem.split("_")[0]

        product_code = PRODUCT_MAPPING.get(artwork_id)

        if not product_code:
            continue

        print(f"\nProcessing {image_path.name}...")

        try:

            product = get_product(product_code)

            cache_path = CACHE_DIR / f"{image_path.stem}.json"

            if cache_path.exists():

                print("Using cached extraction")

                extracted = json.loads(
                    cache_path.read_text(encoding="utf-8")
                )

            else:

                extracted = extract_artwork(
                    image_path.read_bytes()
                )

                cache_path.write_text(
                    json.dumps(
                        extracted,
                        indent=4,
                        ensure_ascii=False
                    ),
                    encoding="utf-8"
                )

                # Allow the API token limit to replenish
                print("Waiting for API rate limit...")
                time.sleep(65)

            findings = validate_artwork(extracted, product)

            if not findings:

                rows.append({
                    "artwork": artwork_id,
                    "error_type": "NONE",
                    "detail": "No compliance findings detected."
                })

            else:

                for finding in findings:

                    rows.append({
                        "artwork": artwork_id,
                        "error_type": finding["error_type"],
                        "detail": (
                            f"Rule {finding['rule']}: "
                            f"{finding['detail']}"
                        )
                    })

            processed += 1

            print("Total findings:", len(findings))

        except Exception as error:

            failed.append(artwork_id)

            print(
                f"Processing failed for {artwork_id}: "
                f"{type(error).__name__}: {error}"
            )

        finally:

            # Allow time for any semantic AI verification
            if not cache_path.exists() or failed:
                time.sleep(65)
            else:
                time.sleep(2)

    output_path = OUTPUT_DIR / "check_results.csv"

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "artwork",
                "error_type",
                "detail"
            ]
        )

        writer.writeheader()
        writer.writerows(rows)

    print("\nBatch processing finished")
    print("Successfully processed:", processed)
    print("Failed artworks:", failed)
    print("Total CSV rows:", len(rows))
    print("CSV saved to:", output_path)

    if failed or processed != 12:
        print("WARNING: CSV is incomplete. Review before submission.")


if __name__ == "__main__":
    process_batch()