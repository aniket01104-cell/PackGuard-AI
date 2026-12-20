import os
import csv
import io
import requests

from pathlib import Path
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

BASE_URL = "http://127.0.0.1:8000"

PASSWORD = os.getenv("DEMO_PASSWORD")


def request(method, endpoint, expected=200, **kwargs):

    response = requests.request(
        method,
        BASE_URL + endpoint,
        timeout=60,
        **kwargs
    )

    assert response.status_code == expected, (
        f"{method} {endpoint}: "
        f"Expected {expected}, "
        f"received {response.status_code}. "
        f"{response.text[:500]}"
    )

    print(
        f"PASS: {method} {endpoint} "
        f"({response.status_code})"
    )

    return response


def login(username):

    response = request(
        "POST",
        "/auth/login",
        json={
            "username": username,
            "password": PASSWORD
        }
    )

    data = response.json()

    assert data["access_token"]
    assert data["user"]["username"] == username

    return {
        "Authorization": (
            f"Bearer {data['access_token']}"
        )
    }


def test_api():

    print("\n--- Health and Authentication ---")

    health = request("GET", "/health").json()

    assert health["database"] == "connected"

    request(
        "POST",
        "/auth/login",
        expected=401,
        json={
            "username": "designer",
            "password": "incorrect-password"
        }
    )

    request(
        "GET",
        "/artworks",
        expected=401
    )

    request(
        "GET",
        "/artworks",
        expected=401,
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    designer_headers = login("designer")

    reviewer_headers = login("design_lead")

    user = request(
        "GET",
        "/auth/me",
        headers=designer_headers
    ).json()

    assert user["role"] == "DESIGNER"

    print("\n--- Products and Dashboard ---")

    products = request(
        "GET",
        "/products",
        headers=designer_headers
    ).json()

    assert len(products) == 8

    dashboard = request(
        "GET",
        "/dashboard",
        headers=designer_headers
    ).json()

    assert dashboard["total_artworks"] >= 1

    print("\n--- Artwork and Version History ---")

    artworks = request(
        "GET",
        "/artworks",
        headers=designer_headers
    ).json()

    assert len(artworks) >= 1

    # Retrieve the existing workflow test artwork

    artwork = request(
        "GET",
        "/artworks/1",
        headers=designer_headers
    ).json()

    versions = artwork["versions"]

    version1 = next(
        v for v in versions
        if v["version_number"] == 1
    )

    version2 = next(
        v for v in versions
        if v["version_number"] == 2
    )

    assert version1["status"] == "REJECTED"

    assert version2["status"] == "READY_FOR_PRINT"

    version1_id = version1["id"]

    version2_id = version2["id"]

    details = request(
        "GET",
        f"/versions/{version1_id}",
        headers=designer_headers
    ).json()

    assert any(
        finding["error_type"] == "MRP_MISMATCH"
        for finding in details["compliance_findings"]
    )

    image = request(
        "GET",
        f"/versions/{version2_id}/image",
        headers=designer_headers
    )

    assert image.headers["Content-Type"] == "image/png"

    assert image.content.startswith(b"\x89PNG")

    print("\n--- Review and Audit History ---")

    reviews = request(
        "GET",
        f"/versions/{version2_id}/reviews",
        headers=designer_headers
    ).json()

    assert len(reviews) == 5

    assert all(
        review["decision"] == "APPROVE"
        for review in reviews
    )

    events = request(
        "GET",
        "/artworks/1/audit",
        headers=designer_headers
    ).json()

    assert len(events) == 12

    audit = request(
        "GET",
        "/artworks/1/audit/verify",
        headers=designer_headers
    ).json()

    assert audit["valid"] is True

    print("\n--- Compliance Report Export ---")

    report1 = request(
        "GET",
        f"/versions/{version1_id}/report",
        headers=designer_headers
    )

    rows1 = list(
        csv.DictReader(io.StringIO(report1.text))
    )

    assert any(
        row["error_type"] == "MRP_MISMATCH"
        for row in rows1
    )

    report2 = request(
        "GET",
        f"/versions/{version2_id}/report",
        headers=designer_headers
    )

    rows2 = list(
        csv.DictReader(io.StringIO(report2.text))
    )

    assert len(rows2) == 1

    assert rows2[0]["error_type"] == "NONE"

    print("\n--- API Permissions ---")

    request(
        "POST",
        "/artworks",
        expected=403,
        headers=reviewer_headers,
        json={
            "product_code": "P2",
            "title": "Unauthorized artwork"
        }
    )

    request(
        "POST",
        "/artworks",
        expected=400,
        headers=designer_headers,
        json={
            "product_code": "INVALID",
            "title": "Invalid product test"
        }
    )

    request(
        "POST",
        "/artworks/1/versions",
        expected=403,
        headers=reviewer_headers,
        files={
            "file": (
                "test.png",
                image.content,
                "image/png"
            )
        }
    )

    request(
        "POST",
        "/artworks/1/versions",
        expected=400,
        headers=designer_headers,
        files={
            "file": (
                "invalid.png",
                b"not an actual image",
                "image/png"
            )
        }
    )

    request(
        "POST",
        f"/versions/{version2_id}/review",
        expected=409,
        headers=reviewer_headers,
        json={
            "decision": "APPROVE",
            "comment": "Repeated approval test"
        }
    )

    request(
        "GET",
        "/artworks/999999999",
        expected=404,
        headers=designer_headers
    )

    print("\n" + "=" * 45)
    print("ALL API INTEGRATION CHECKS PASSED")
    print("=" * 45)


if __name__ == "__main__":
    test_api()