import json

from backend.validator import validate_declaration_formats


clean_artwork = {
    "mrp": "Rs 649.00",
    "mrp_printed_label": "MRP Rs 649.00",
    "inclusive_of_all_taxes_declaration": "Inclusive of all taxes",
    "tax_declaration_next_to_mrp": True,
    "batch_number": "PGB2611A",
    "batch_printed_label": "Batch No.:",
    "manufacturing_date": "11/2026",
    "expiry_date": "10/2028",
    "expiry_printed_label": "Use before:"
}


defective_artwork = {
    "mrp": "649",
    "mrp_printed_label": "Price 649",
    "inclusive_of_all_taxes_declaration": "Inclusive of all taxes",
    "tax_declaration_next_to_mrp": False,
    "batch_number": "PGB2611A",
    "batch_printed_label": "Code:",
    "manufacturing_date": "15/2026",
    "expiry_date": "18/2028",
    "expiry_printed_label": "Valid until:"
}


for name, artwork in [
    ("Clean artwork", clean_artwork),
    ("Defective artwork", defective_artwork)
]:

    errors = validate_declaration_formats(artwork)

    print(f"\n{name}")
    print("Total findings:", len(errors))
    print(json.dumps(errors, indent=4))