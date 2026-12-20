
import os
import uuid

import requests

from dotenv import load_dotenv


load_dotenv()

BASE_URL = "http://127.0.0.1:8000"

PASSWORD = os.getenv("DEMO_PASSWORD")

if not PASSWORD:
    raise RuntimeError("DEMO_PASSWORD is missing")

passed = 0


def check(condition, message):

    global passed

    assert condition, message

    passed += 1

    print(f"PASS {passed}: {message}")


def api(
    method,
    endpoint,
    token=None,
    expected=200,
    **kwargs
):

    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.request(
        method,
        BASE_URL + endpoint,
        headers=headers,
        timeout=60,
        **kwargs
    )

    assert response.status_code == expected, (
        f"{method} {endpoint}\n"
        f"Expected: {expected}\n"
        f"Received: {response.status_code}\n"
        f"Response: {response.text}"
    )

    return response.json()


def login(username):

    result = api(
        "POST",
        "/auth/login",
        json={
            "username": username,
            "password": PASSWORD
        }
    )

    return result["access_token"], result["user"]


def run_tests():

    print("\n" + "=" * 60)
    print("PACKGUARD AI - PRODUCT MANAGEMENT TESTS")
    print("=" * 60)

    # 1. Authentication

    admin_token, admin = login("product_admin")

    designer_token, designer = login("designer")

    reviewer_token, reviewer = login("design_lead")

    check(
        admin["role"] == "PRODUCT_ADMIN",
        "Product Administrator authentication"
    )

    check(
        designer["role"] == "DESIGNER",
        "Designer authentication"
    )

    check(
        reviewer["role"] == "DESIGN_LEAD",
        "Design Lead authentication"
    )

    # 2. Existing products

    products = api(
        "GET",
        "/products",
        designer_token
    )

    original_codes = {
        f"P{i}" for i in range(1, 9)
    }

    available_codes = {
        product["product_code"]
        for product in products
    }

    check(
        original_codes.issubset(available_codes),
        "All eight original products are available"
    )

    original_product = api(
        "GET",
        "/products/P2",
        designer_token
    )

    check(
        original_product["mrp_inr"] == 449,
        "Original Rosemary Hair Growth Oil MRP preserved"
    )

    check(
        len(original_product["ingredients"]) > 0,
        "Approved ingredients returned correctly"
    )

    # 3. Synthetic product registration

    product_code = (
        "TEST_" + uuid.uuid4().hex[:8].upper()
    )

    product_data = {
        "product_code": product_code,
        "product_name": "Synthetic Test Face Serum",
        "variant": "Hydration",
        "net_quantity": "30 ml",
        "mrp_inr": 399,
        "ingredients": [
            "Aqua",
            "Glycerin",
            "Niacinamide"
        ],
        "approved_claims": [
            "Lightweight formula",
            "Helps hydrate skin"
        ],
        "change_reason": (
            "Synthetic integration testing only"
        )
    }

    api(
        "POST",
        "/products",
        designer_token,
        expected=403,
        json=product_data
    )

    check(
        True,
        "Designer cannot register products"
    )

    api(
        "POST",
        "/products",
        reviewer_token,
        expected=403,
        json=product_data
    )

    check(
        True,
        "Reviewer cannot register products"
    )

    product = api(
        "POST",
        "/products",
        admin_token,
        expected=201,
        json=product_data
    )

    check(
        product["product_code"] == product_code,
        "Administrator registered a new product"
    )

    check(
        product["specification_version"] == 1,
        "New product starts at specification version 1"
    )

    api(
        "POST",
        "/products",
        admin_token,
        expected=409,
        json=product_data
    )

    check(
        True,
        "Duplicate product code rejected"
    )

    # 4. Product specification updates

    update_data = {
        key: value
        for key, value in product_data.items()
        if key != "product_code"
    }

    update_data["mrp_inr"] = 449

    update_data["net_quantity"] = "50 ml"

    update_data["ingredients"] = [
        "Aqua",
        "Glycerin",
        "Niacinamide",
        "Sodium Hyaluronate"
    ]

    update_data["change_reason"] = (
        "Synthetic price and formulation update"
    )

    update_data["expected_version"] = 1

    api(
        "PUT",
        f"/products/{product_code}",
        designer_token,
        expected=403,
        json=update_data
    )

    check(
        True,
        "Designer cannot modify approved specifications"
    )

    updated = api(
        "PUT",
        f"/products/{product_code}",
        admin_token,
        json=update_data
    )

    check(
        updated["mrp_inr"] == 449,
        "Administrator updated approved MRP"
    )

    check(
        updated["net_quantity"] == "50 ml",
        "Administrator updated net quantity"
    )

    check(
        len(updated["ingredients"]) == 4,
        "Administrator updated ingredients"
    )

    check(
        updated["specification_version"] == 2,
        "Specification revision increased to version 2"
    )

    api(
        "PUT",
        f"/products/{product_code}",
        admin_token,
        expected=409,
        json=update_data
    )

    check(
        True,
        "Outdated specification update rejected"
    )

    # 5. Specification history

    history = api(
        "GET",
        f"/products/{product_code}/history",
        admin_token
    )

    check(
        len(history) == 2,
        "Both specification revisions recorded"
    )

    latest_history = history[0]

    check(
        latest_history[
            "previous_specification"
        ]["mrp_inr"] == 399,
        "Previous approved price preserved"
    )

    check(
        latest_history[
            "new_specification"
        ]["mrp_inr"] == 449,
        "Updated approved price recorded"
    )

    check(
        latest_history["changed_by"] == admin["id"],
        "Administrator identity recorded"
    )

    check(
        latest_history["change_reason"]
        == update_data["change_reason"],
        "Specification change reason recorded"
    )

    # 6. Draft creation using a newly registered product

    artwork_data = {
        "product_code": product_code,
        "title": f"Integration Test Draft {product_code}"
    }

    api(
        "POST",
        "/artworks",
        admin_token,
        expected=403,
        json=artwork_data
    )

    check(
        True,
        "Product Administrator cannot create artwork"
    )

    draft = api(
        "POST",
        "/artworks",
        designer_token,
        expected=201,
        json=artwork_data
    )

    draft_id = draft["id"]

    check(
        draft["product_code"] == product_code,
        "Designer can create artwork for newly registered product"
    )

    check(
        draft["latest_version"] is None,
        "Unfinished artwork correctly identified as draft"
    )

    # 7. Draft deletion permissions

    api(
        "DELETE",
        f"/artworks/{draft_id}",
        reviewer_token,
        expected=403
    )

    check(
        True,
        "Reviewer cannot delete artwork drafts"
    )

    api(
        "DELETE",
        f"/artworks/{draft_id}",
        admin_token,
        expected=403
    )

    check(
        True,
        "Product Administrator cannot delete artwork drafts"
    )

    result = api(
        "DELETE",
        f"/artworks/{draft_id}",
        designer_token
    )

    check(
        result["archived"] is True,
        "Designer successfully removed own unfinished draft"
    )

    # 8. Archived draft visibility

    active_artworks = api(
        "GET",
        "/artworks",
        designer_token
    )

    check(
        all(
            artwork["id"] != draft_id
            for artwork in active_artworks
        ),
        "Archived draft removed from active artwork list"
    )

    archived = api(
        "GET",
        "/artworks/archived",
        designer_token
    )

    check(
        any(
            artwork["id"] == draft_id
            for artwork in archived
        ),
        "Archived draft retained in database"
    )

    api(
        "GET",
        f"/artworks/{draft_id}",
        designer_token,
        expected=404
    )

    check(
        True,
        "Archived draft cannot be opened as active artwork"
    )

    # 9. Audit preservation

    audit = api(
        "GET",
        f"/artworks/{draft_id}/audit",
        designer_token
    )

    actions = [
        event["action"]
        for event in audit
    ]

    check(
        "ARTWORK_CREATED" in actions,
        "Original draft creation audit preserved"
    )

    check(
        "DRAFT_ARCHIVED" in actions,
        "Draft removal recorded in audit history"
    )

    # 10. Dashboard

    dashboard = api(
        "GET",
        "/dashboard",
        admin_token
    )

    check(
        dashboard["total_products"] >= 9,
        "Dashboard includes newly registered product"
    )

    check(
        dashboard["archived_drafts"] >= 1,
        "Dashboard tracks archived drafts"
    )

    # 11. Original assessment data remains unchanged

    original_product = api(
        "GET",
        "/products/P2",
        designer_token
    )

    check(
        original_product["mrp_inr"] == 449,
        "Original assessment product remains unchanged"
    )

    print("\n" + "=" * 60)

    print(f"ALL {passed} TESTS PASSED")

    print("Synthetic product:", product_code)

    print("Archived test draft:", draft_id)

    print("=" * 60)


if __name__ == "__main__":
    run_tests()
