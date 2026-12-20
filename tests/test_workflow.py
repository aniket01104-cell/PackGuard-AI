import time
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

from backend.database import SessionLocal
from backend.models import User, ReviewDecision
from backend.audit import verify_audit_history

from backend.workflow import (
    create_artwork,
    upload_version,
    run_compliance_check,
    submit_review
)


ROOT = Path(__file__).resolve().parents[1]

ARTWORK_DIR = ROOT / "data" / "artworks"


def expect_error(function, expected_status):

    try:

        function()

    except HTTPException as error:

        assert error.status_code == expected_status, (
            f"Expected {expected_status}, "
            f"received {error.status_code}"
        )

        print(f"PASS: {error.detail}")

    else:

        raise AssertionError(
            "Expected an error but action succeeded"
        )


def test_workflow():

    db = SessionLocal()

    try:

        users = {
            user.username: user
            for user in db.query(User).all()
        }

        designer = users["designer"]

        # 1. Create artwork
        artwork = create_artwork(
            db,
            designer,
            "P2",
            f"Rosemary Hair Oil Test {uuid4().hex[:8]}"
        )

        print("\nPASS: Artwork created")
        print("Artwork ID:", artwork.id)

        # 2. Upload original A02
        original_path = (
            ARTWORK_DIR /
            "A02_Rosemary_Hair_Growth_Oil.png"
        )

        version1 = upload_version(
            db,
            designer,
            artwork.id,
            original_path.name,
            original_path.read_bytes(),
            "image/png"
        )

        assert version1.version_number == 1
        assert version1.status == "PENDING_CHECK"

        print("PASS: Version 1 uploaded")

        # 3. Prevent approval before AI check
        expect_error(
            lambda: submit_review(
                db,
                users["design_lead"],
                version1.id,
                "APPROVE"
            ),
            409
        )

        db.rollback()

        # 4. Run AI compliance check
        print("\nRunning AI check for Version 1...")

        version1 = run_compliance_check(
            db,
            designer,
            version1.id
        )

        assert version1.status == "UNDER_REVIEW"

        assert any(
            finding["error_type"] == "MRP_MISMATCH"
            for finding in version1.compliance_findings
        )

        print("PASS: Incorrect MRP detected")

        # 5. Prevent uploader approval
        expect_error(
            lambda: submit_review(
                db,
                designer,
                version1.id,
                "APPROVE"
            ),
            403
        )

        db.rollback()

        # 6. Prevent skipping review stages
        expect_error(
            lambda: submit_review(
                db,
                users["quality"],
                version1.id,
                "APPROVE"
            ),
            403
        )

        db.rollback()

        # 7. Require rejection comment
        expect_error(
            lambda: submit_review(
                db,
                users["design_lead"],
                version1.id,
                "REJECT"
            ),
            400
        )

        db.rollback()

        # 8. Reject original version
        version1 = submit_review(
            db,
            users["design_lead"],
            version1.id,
            "REJECT",
            "Incorrect MRP. Change Rs 499 to Rs 449."
        )

        assert version1.status == "REJECTED"

        print("PASS: Version 1 rejected with comment")

        # 9. Prevent duplicate image upload
        expect_error(
            lambda: upload_version(
                db,
                designer,
                artwork.id,
                original_path.name,
                original_path.read_bytes(),
                "image/png"
            ),
            400
        )

        db.rollback()

        # 10. Upload corrected version
        revised_path = (
            ARTWORK_DIR /
            "A02_v2_Rosemary_Hair_Growth_Oil.png"
        )

        version2 = upload_version(
            db,
            designer,
            artwork.id,
            revised_path.name,
            revised_path.read_bytes(),
            "image/png"
        )

        assert version2.version_number == 2
        assert version2.current_stage == 0

        print("PASS: Version 2 uploaded")

        # Avoid Groq output token rate limit
        print("\nWaiting 65 seconds for API rate limit...")

        time.sleep(65)

        # 11. Check corrected artwork
        print("Running AI check for Version 2...")

        version2 = run_compliance_check(
            db,
            designer,
            version2.id
        )

        assert version2.status == "UNDER_REVIEW"

        assert version2.compliance_findings == [], (
            version2.compliance_findings
        )

        print("PASS: Corrected version has no findings")

        # 12. Complete all five approvals
        reviewer_names = [
            "design_lead",
            "brand_manager",
            "regulatory",
            "quality",
            "print_vendor"
        ]

        for stage, username in enumerate(
            reviewer_names
        ):

            version2 = submit_review(
                db,
                users[username],
                version2.id,
                "APPROVE",
                "Reviewed and approved."
            )

            assert version2.current_stage == stage + 1

            if stage < 4:

                assert version2.status == "UNDER_REVIEW"

            else:

                assert version2.status == "READY_FOR_PRINT"

            print(f"PASS: {username} approved")

        # 13. Verify final status
        assert version2.status == "READY_FOR_PRINT"

        print("\nPASS: Version 2 is READY_FOR_PRINT")

        db.refresh(version1)

        assert version1.status == "REJECTED"

        print("PASS: Version 1 rejection history preserved")

        # 14. Verify review history
        reviews = db.query(ReviewDecision).filter(
            ReviewDecision.version_id == version2.id
        ).order_by(
            ReviewDecision.stage
        ).all()

        assert len(reviews) == 5

        for review in reviews:

            assert review.decision == "APPROVE"
            assert review.duration_seconds >= 0

        print("PASS: All approvals and timings recorded")

        # 15. Prevent repeated approval
        expect_error(
            lambda: submit_review(
                db,
                users["print_vendor"],
                version2.id,
                "APPROVE"
            ),
            409
        )

        db.rollback()

        # 16. Verify audit integrity
        result = verify_audit_history(
            db,
            artwork.id
        )

        assert result["valid"], result

        print("PASS: Audit history integrity verified")
        print("Audit events:", result["total_events"])

        print("\n" + "=" * 45)
        print("ALL WORKFLOW CHECKS PASSED")
        print("Artwork ID:", artwork.id)
        print("Version 1:", version1.status)
        print("Version 2:", version2.status)
        print("=" * 45)

    finally:

        db.rollback()
        db.close()


if __name__ == "__main__":
    test_workflow()