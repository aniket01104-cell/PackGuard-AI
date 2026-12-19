import json

from backend.product_master import get_product
from backend.validator import validate_claims

product = get_product("P1")

test_cases = {

    "Clean artwork": {
        "marketing_claims": [
            "Boosts radiance",
            "Lightweight, non-sticky",
            "Suitable for all skin types"
        ]
    },

    "Defective artwork": {
        "marketing_claims": [
            "Cures acne",
            "100% guaranteed results"
        ]
    },

    "Semantic claims artwork": {
        "marketing_claims": [
            "Helps boost skin radiance",
            "Removes wrinkles"
        ]
    }

}

for name, extracted in test_cases.items():

    findings = validate_claims(extracted, product)

    print(f"\n{name}")
    print("Total findings:", len(findings))

    print(
        json.dumps(
            findings,
            indent=4,
            ensure_ascii=False
        )
    )