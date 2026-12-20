import re


def normalize_text(value):
    """Normalize text for comparison."""

    return " ".join(str(value or "").lower().split())


def extract_price(value):
    """Extract the numerical MRP from printed text."""

    match = re.search(r"\d+(?:\.\d+)?", str(value or "").replace(",", ""))

    return float(match.group()) if match else None


def validate_mandatory(extracted, product):
    """Validate mandatory packaging declarations."""

    errors = []

    def add_error(rule, error_type, detail):
        errors.append({
            "rule": rule,
            "error_type": error_type,
            "detail": detail
        })

    # Rule 1.1 - Product name
    printed_name = normalize_text(
        extracted.get("product_name")
    )

    printed_variant = normalize_text(
        extracted.get("product_variant")
    )

    approved_name = normalize_text(
        product["product_name"]
    )

    combined_name = normalize_text(
        f"{printed_name} {printed_variant}"
    )

    if approved_name not in (printed_name, combined_name):

        add_error(
            "1.1",
            "PRODUCT_NAME_MISMATCH",
            f"Expected {product['product_name']}, "
            f"found {extracted.get('product_name')}"
        )


    # Rule 1.2 - Net quantity
    if normalize_text(extracted.get("net_quantity")) != normalize_text(product["net_quantity"]):

        add_error(
            "1.2",
            "NET_QUANTITY_MISMATCH",
            f"Expected {product['net_quantity']}, "
            f"found {extracted.get('net_quantity')}"
        )

    # Rule 1.3 - MRP
    printed_mrp = extract_price(extracted.get("mrp"))

    mrp_font_size = normalize_text(
        extracted.get("mrp_relative_font_size")
    )

    if printed_mrp is None:

        add_error(
            "1.3",
            "MRP_REVIEW_REQUIRED",
            "MRP is missing or unreadable."
        )

    elif mrp_font_size == "smaller":

        add_error(
            "1.3",
            "MRP_REVIEW_REQUIRED",
            f"AI extracted Rs {printed_mrp}, but the "
            "small printed text requires human verification. "
            f"Approved MRP: Rs {product['mrp_inr']}."
        )

    elif printed_mrp != product["mrp_inr"]:

        add_error(
            "1.3",
            "MRP_MISMATCH",
            f"Expected Rs {product['mrp_inr']}, "
            f"found {extracted.get('mrp')}"
        )

    # Rule 1.4 - Tax declaration
    tax_text = normalize_text(
        extracted.get("inclusive_of_all_taxes_declaration")
    )

    if "inclusive of all taxes" not in tax_text:

        add_error(
            "1.4",
            "TAX_DECLARATION_MISSING",
            "Inclusive of all taxes declaration is missing."
        )

    # Rules 1.5, 1.6, 1.7 and 1.9
    required_fields = [
        ("1.5", "batch_number", "BATCH_NUMBER_MISSING"),
        ("1.6", "manufacturing_date", "MFG_DATE_MISSING"),
        ("1.7", "expiry_date", "EXPIRY_DATE_MISSING"),
        ("1.9", "manufacturing_licence_number", "LICENCE_NUMBER_MISSING")
    ]

    for rule, field, error_type in required_fields:

        if not normalize_text(extracted.get(field)):

            add_error(
                rule,
                error_type,
                f"{field.replace('_', ' ').capitalize()} is missing or unreadable."
            )

    # Rule 1.8 - Manufacturer details
    address = extracted.get("manufacturer_name_and_address") or ""

    if not address.strip():

        add_error(
            "1.8",
            "MANUFACTURER_DETAILS_MISSING",
            "Manufacturer name and address are missing."
        )

    elif not re.search(r"\b[1-9]\d{5}\b", address):

        add_error(
            "1.8",
            "PIN_CODE_MISSING",
            "Manufacturer address does not contain a valid-looking PIN code."
        )

    # Rule 1.10 - Customer care
    email = normalize_text(extracted.get("customer_care_email"))
    phone = normalize_text(extracted.get("customer_care_phone"))

    if not email and not phone:

        add_error(
            "1.10",
            "CUSTOMER_CARE_MISSING",
            "Both customer care email and phone are missing."
        )

    # Rule 1.11 - Ingredients
    printed_ingredients = [
        normalize_text(item)
        for item in (extracted.get("ingredients") or [])
    ]

    approved_ingredients = [
        normalize_text(item)
        for item in product["ingredients"]
    ]

    if printed_ingredients != approved_ingredients:

       missing = [
        item for item in approved_ingredients
        if item not in printed_ingredients
    ]

       unexpected = [
        item for item in printed_ingredients
        if item not in approved_ingredients
    ]

       if missing:

        add_error(
            "1.11",
            "INGREDIENTS_MISSING",
            f"Missing approved ingredients: {', '.join(missing)}."
        )

       if unexpected:

        add_error(
            "1.11",
            "UNEXPECTED_INGREDIENTS",
            f"Unexpected ingredients: {', '.join(unexpected)}."
        )

       if not missing and not unexpected:

        add_error(
            "1.11",
            "INGREDIENT_ORDER_MISMATCH",
            "Ingredients are not listed in the approved order or frequency."
        )

    # Rule 1.12 - Directions and cautions
    if not normalize_text(extracted.get("directions_for_use")):

        add_error(
            "1.12",
            "DIRECTIONS_MISSING",
            "Directions for use are missing."
        )

    if not normalize_text(extracted.get("cautions")):

        add_error(
            "1.12",
            "CAUTIONS_MISSING",
            "Caution information is missing."
        )

    return errors


def validate_legibility(extracted):
    """Validate font sizes and spelling."""

    errors = []

    # Rule 2.1 - Relative font sizes
    font_fields = [
        ("mrp_relative_font_size", "MRP", "MRP_FONT_TOO_SMALL"),
        (
            "net_quantity_relative_font_size",
            "Net quantity",
            "NET_QUANTITY_FONT_TOO_SMALL"
        )
    ]

    for field, label, error_type in font_fields:
        declaration_field = (
            "mrp"
            if field == "mrp_relative_font_size"
            else "net_quantity"
        )
        size = normalize_text(extracted.get(field))
        if (
            declaration_field in extracted
            and not normalize_text(
                extracted.get(declaration_field)
            )
            and size != "smaller"
        ):
            continue

        if size == "smaller":

            errors.append({
                "rule": "2.1",
                "error_type": error_type,
                "detail": (
                    f"{label} text is smaller than "
                    "the ingredient list text."
                )
            })

        elif size not in ("equal", "larger"):

            errors.append({
                "rule": "2.1",
                "error_type": "FONT_SIZE_REVIEW_REQUIRED",
                "detail": (
                    f"Unable to reliably determine "
                    f"the relative font size of {label}."
                )
            })

    # Rule 2.2 - Spelling
    spelling_issues = extracted.get("spelling_issues")

    if not isinstance(spelling_issues, list):

        errors.append({
            "rule": "2.2",
            "error_type": "SPELLING_REVIEW_REQUIRED",
            "detail": "Spelling inspection result is unavailable."
        })

        return errors

    for issue in spelling_issues:

        printed = issue.get("printed_text")
        correction = issue.get("suggested_correction")
        location = issue.get("location")

        errors.append({
            "rule": "2.2",
            "error_type": "SPELLING_ERROR",
            "detail": (
                f"Found '{printed}' instead of "
                f"'{correction}' at {location}."
            )
        })

    return errors


def validate_claims(extracted, product):
    """Validate marketing claims using rules and AI."""

    errors = []
    unmatched_claims = []

    medical_words = [
        "cure",
        "cures",
        "treat",
        "treatment",
        "heal",
        "prevent",
        "disease",
        "medicine",
        "clinically proven"
    ]

    absolute_words = [
        "100%",
        "guaranteed",
        "permanent",
        "instant results",
        "miracle"
    ]

    approved_claims = product["approved_claims"]

    normalized_approved = [
        normalize_text(claim)
        for claim in approved_claims
    ]

    claims = extracted.get("marketing_claims")

    if not isinstance(claims, list):

        return [{
            "rule": "3.1",
            "error_type": "CLAIMS_REVIEW_REQUIRED",
            "detail": "Marketing claim extraction is unavailable."
        }]

    def contains_word(text, word):

        pattern = r"(?<!\w)" + re.escape(word) + r"(?!\w)"

        return bool(re.search(pattern, text))

    for claim in claims:

        normalized_claim = normalize_text(claim)

        if not normalized_claim:
            continue

        medical_matches = []
        absolute_matches = []

        # Rule 3.2 - Medical claims
        for word in medical_words:

            if contains_word(normalized_claim, word):

                if (
                    word == "clinically proven"
                    and normalized_claim in normalized_approved
                ):
                    continue

                medical_matches.append(word)

        if medical_matches:

            errors.append({
                "rule": "3.2",
                "error_type": "PROHIBITED_MEDICAL_CLAIM",
                "detail": (
                    f"Claim '{claim}' contains prohibited wording: "
                    f"{', '.join(medical_matches)}."
                )
            })

        # Rule 3.3 - Absolute claims
        for word in absolute_words:

            if contains_word(normalized_claim, word):

                absolute_matches.append(word)

        if absolute_matches:

            errors.append({
                "rule": "3.3",
                "error_type": "PROHIBITED_ABSOLUTE_CLAIM",
                "detail": (
                    f"Claim '{claim}' contains prohibited wording: "
                    f"{', '.join(absolute_matches)}."
                )
            })

        # Prohibited claims do not require semantic verification
        if medical_matches or absolute_matches:
            continue

        # Exact approved claims do not require AI verification
        if normalized_claim in normalized_approved:
            continue

        if claim not in unmatched_claims:
            unmatched_claims.append(claim)

    # Rule 3.1 - Semantic verification
    if unmatched_claims:

        semantic_results = {}

        try:

            from backend.vision import verify_claims

            response = verify_claims(
                unmatched_claims,
                approved_claims
            )

            results = response.get("results")

            if not isinstance(results, list):
                raise ValueError("Invalid semantic response")

            for result in results:

                if not isinstance(result, dict):
                    continue

                claim = result.get("claim")

                if claim in unmatched_claims:

                    if claim in semantic_results:
                        semantic_results[claim] = {}
                    else:
                        semantic_results[claim] = result

        except Exception as error:

            print(
                "Semantic verification unavailable:",
                type(error).__name__
            )

            semantic_results = {}

        for claim in unmatched_claims:

            result = semantic_results.get(claim, {})

            status = result.get("status")

            matched_claim = normalize_text(
                result.get("matched_claim")
            )

            reason = result.get("reason") or (
                "Reliable semantic verification is unavailable."
            )

            if (
                status == "equivalent"
                and matched_claim in normalized_approved
            ):
                continue

            if status == "unapproved":

                errors.append({
                    "rule": "3.1",
                    "error_type": "UNAPPROVED_CLAIM",
                    "detail": f"Claim '{claim}': {reason}"
                })

            else:

                errors.append({
                    "rule": "3.1",
                    "error_type": "CLAIM_REVIEW_REQUIRED",
                    "detail": f"Claim '{claim}': {reason}"
                })

    return errors


def valid_month_year(value):
    """Check whether a date contains a valid month and year."""

    text = normalize_text(value)

    numeric_pattern = (
        r"(?:0?[1-9]|1[0-2])[/.\-\s](?:\d{4}|\d{2})"
    )

    named_pattern = (
        r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|"
        r"apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
        r"aug(?:ust)?|sep(?:t(?:ember)?)?|"
        r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
        r"[\s,./-]+(?:\d{4}|\d{2})"
    )

    return bool(
        re.fullmatch(numeric_pattern, text)
        or re.fullmatch(named_pattern, text)
    )


def validate_declaration_formats(extracted):
    """Validate printed labels, date formats and positioning."""

    errors = []

    def add_error(rule, error_type, detail):

        errors.append({
            "rule": rule,
            "error_type": error_type,
            "detail": detail
        })

    # Rule 1.3 - MRP format
    mrp_label = normalize_text(
        extracted.get("mrp_printed_label")
    )

    if extracted.get("mrp"):

        if not re.fullmatch(
            r"(?:mrp\s*:?\s*rs\.?\s*|(?:mrp\s*:?\s*)?₹\s*)"
            r"\d[\d,]*(?:\.\d+)?",
            mrp_label
        ):

            add_error(
                "1.3",
                "MRP_FORMAT_INVALID",
                f"Incorrect or unreadable MRP format: {mrp_label}"
            )

    # Rule 1.4 - Tax declaration position
    tax_position = extracted.get(
        "tax_declaration_next_to_mrp"
    )

    tax_text = normalize_text(
        extracted.get("inclusive_of_all_taxes_declaration")
    )

    if "inclusive of all taxes" in tax_text:

        if tax_position is False:

            add_error(
                "1.4",
                "TAX_DECLARATION_POSITION_INVALID",
                "Tax declaration is not positioned next to the MRP."
            )

        elif tax_position is not True:

            add_error(
                "1.4",
                "TAX_POSITION_REVIEW_REQUIRED",
                "Unable to verify the tax declaration position."
            )

    # Rule 1.5 - Batch number label
    batch_label = normalize_text(
        extracted.get("batch_printed_label")
    )

    if extracted.get("batch_number"):

        if not re.match(r"^batch\s+no\b\.?", batch_label):

            add_error(
                "1.5",
                "BATCH_LABEL_INVALID",
                f"Expected 'Batch No.', found '{batch_label}'."
            )

    # Rule 1.6 - Manufacturing date format
    manufacturing_date = extracted.get("manufacturing_date")

    if manufacturing_date and not valid_month_year(manufacturing_date):

        add_error(
            "1.6",
            "MFG_DATE_FORMAT_INVALID",
            f"Invalid manufacturing month/year: {manufacturing_date}"
        )

    # Rule 1.7 - Expiry label and date format
    expiry_label = normalize_text(
        extracted.get("expiry_printed_label")
    )

    expiry_date = extracted.get("expiry_date")

    if expiry_date:

        if not re.match(
            r"^(?:use before|expiry)\b",
            expiry_label
        ):

            add_error(
                "1.7",
                "EXPIRY_LABEL_INVALID",
                f"Expected 'Use before' or 'Expiry', found '{expiry_label}'."
            )

        if not valid_month_year(expiry_date):

            add_error(
                "1.7",
                "EXPIRY_DATE_FORMAT_INVALID",
                f"Invalid expiry month/year: {expiry_date}"
            )

    return errors


def validate_artwork(extracted, product):
    """Run all compliance checks on an artwork."""

    findings = []

    findings.extend(
        validate_mandatory(extracted, product)
    )

    findings.extend(
        validate_declaration_formats(extracted)
    )

    findings.extend(
        validate_legibility(extracted)
    )

    findings.extend(
        validate_claims(extracted, product)
    )

    findings.sort(
        key=lambda item: tuple(
            int(number)
            for number in item["rule"].split(".")
        )
    )

    return findings