import json

from backend.validator import validate_legibility


# Test 1 - Correct artwork
clean_artwork = {
    "mrp_relative_font_size": "larger",
    "net_quantity_relative_font_size": "equal",
    "spelling_issues": []
}


# Test 2 - Artwork with violations
defective_artwork = {
    "mrp_relative_font_size": "smaller",
    "net_quantity_relative_font_size": "smaller",
    "spelling_issues": [
        {
            "printed_text": "INGREDENTS",
            "suggested_correction": "INGREDIENTS",
            "location": "Back panel heading"
        }
    ]
}


# Test 3 - Uncertain extraction
uncertain_artwork = {
    "mrp_relative_font_size": "uncertain",
    "net_quantity_relative_font_size": None,
    "spelling_issues": []
}


for name, artwork in [
    ("Clean artwork", clean_artwork),
    ("Defective artwork", defective_artwork),
    ("Uncertain artwork", uncertain_artwork)
]:

    errors = validate_legibility(artwork)

    print(f"\n{name}")
    print("Total findings:", len(errors))
    print(json.dumps(errors, indent=4))