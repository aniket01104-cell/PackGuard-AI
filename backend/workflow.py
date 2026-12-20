import hashlib

from fastapi import HTTPException

from backend.models import (
    Artwork,
    ArtworkVersion,
    ReviewDecision,
    utc_now
)

from backend.auth import REVIEW_ROLES
from backend.audit import add_audit_event
from backend.product_master import get_product
from backend.vision import extract_artwork
from backend.validator import validate_artwork


def get_locked_artwork(db, artwork_id):

    artwork = db.query(Artwork).filter(
        Artwork.id == artwork_id
    ).with_for_update().first()

    if artwork is None:
        raise HTTPException(
            status_code=404,
            detail="Artwork not found"
        )

    return artwork


def get_latest_version(db, artwork_id):

    return db.query(ArtworkVersion).filter(
        ArtworkVersion.artwork_id == artwork_id
    ).order_by(
        ArtworkVersion.version_number.desc()
    ).first()


def create_artwork(db, user, product_code, title):

    if user.role != "DESIGNER":
        raise HTTPException(
            status_code=403,
            detail="Only designers can create artworks"
        )

    if get_product(product_code) is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid product code"
        )

    if not title.strip() or len(title.strip()) > 255:
        raise HTTPException(
            status_code=400,
            detail="Invalid artwork title"
        )

    artwork = Artwork(
        product_code=product_code,
        title=title.strip(),
        created_by=user.id
    )

    db.add(artwork)
    db.flush()

    add_audit_event(
        db,
        artwork.id,
        None,
        user.id,
        "ARTWORK_CREATED",
        {
            "title": artwork.title,
            "product_code": product_code
        }
    )

    db.commit()

    return artwork


def upload_version(
    db,
    user,
    artwork_id,
    filename,
    image_bytes,
    mime_type
):

    if user.role != "DESIGNER":
        raise HTTPException(
            status_code=403,
            detail="Only designers can upload versions"
        )

    artwork = get_locked_artwork(db, artwork_id)

    if artwork.created_by != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the artwork owner can upload versions"
        )

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Empty image"
        )

    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Image exceeds the 10 MB limit"
        )

    if mime_type not in ("image/png", "image/jpeg"):
        raise HTTPException(
            status_code=400,
            detail="Only PNG and JPEG images are supported"
        )

    latest = get_latest_version(db, artwork_id)

    if latest and latest.status not in (
        "REJECTED",
        "READY_FOR_PRINT"
    ):
        raise HTTPException(
            status_code=409,
            detail="The current version is still being processed or reviewed"
        )

    image_hash = hashlib.sha256(
        image_bytes
    ).hexdigest()

    if latest and latest.image_hash == image_hash:
        raise HTTPException(
            status_code=400,
            detail="The uploaded image is identical to the latest version"
        )

    version_number = (
        latest.version_number + 1
        if latest else 1
    )

    version = ArtworkVersion(
        artwork_id=artwork_id,
        version_number=version_number,
        filename=filename[:255],
        image_data=image_bytes,
        mime_type=mime_type,
        image_hash=image_hash,
        uploaded_by=user.id,
        status="PENDING_CHECK",
        current_stage=0
    )

    db.add(version)
    db.flush()

    add_audit_event(
        db,
        artwork_id,
        version.id,
        user.id,
        "VERSION_UPLOADED",
        {
            "version_number": version_number,
            "filename": version.filename,
            "image_hash": image_hash
        }
    )

    db.commit()

    return version


def run_compliance_check(db, user, version_id):

    version = db.get(ArtworkVersion, version_id)

    if version is None:
        raise HTTPException(
            status_code=404,
            detail="Version not found"
        )

    artwork = get_locked_artwork(
        db, version.artwork_id
    )

    db.refresh(version)

    if user.role != "DESIGNER" or version.uploaded_by != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the uploader can initiate the compliance check"
        )

    if version.status not in (
        "PENDING_CHECK",
        "CHECK_FAILED"
    ):
        raise HTTPException(
            status_code=409,
            detail="Compliance check is not allowed in the current state"
        )

    product = get_product(artwork.product_code)

    try:

        extracted = extract_artwork(
            version.image_data,
            version.mime_type
        )

        findings = validate_artwork(
            extracted,
            product
        )

    except Exception as error:

        version.status = "CHECK_FAILED"

        add_audit_event(
            db,
            artwork.id,
            version.id,
            user.id,
            "COMPLIANCE_CHECK_FAILED",
            {
                "error_type": type(error).__name__
            }
        )

        db.commit()

        raise HTTPException(
            status_code=503,
            detail="Compliance check failed. Please retry."
        )

    version.extracted_data = extracted
    version.compliance_findings = findings
    version.status = "UNDER_REVIEW"
    version.current_stage = 0
    version.stage_started_at = utc_now()

    add_audit_event(
        db,
        artwork.id,
        version.id,
        user.id,
        "COMPLIANCE_CHECK_COMPLETED",
        {
            "total_findings": len(findings),
            "findings": findings,
            "next_reviewer": REVIEW_ROLES[0]
        }
    )

    db.commit()

    return version


def submit_review(
    db,
    user,
    version_id,
    decision,
    comment=""
):

    version = db.get(ArtworkVersion, version_id)

    if version is None:
        raise HTTPException(
            status_code=404,
            detail="Version not found"
        )

    artwork = get_locked_artwork(
        db, version.artwork_id
    )

    db.refresh(version)

    if version.status != "UNDER_REVIEW":
        raise HTTPException(
            status_code=409,
            detail="This version is not awaiting review"
        )

    if version.compliance_findings is None:
        raise HTTPException(
            status_code=409,
            detail="Compliance check has not been completed"
        )

    if user.id == version.uploaded_by:
        raise HTTPException(
            status_code=403,
            detail="Uploaders cannot approve their own artwork"
        )

    required_role = REVIEW_ROLES[
        version.current_stage
    ]

    if user.role != required_role:
        raise HTTPException(
            status_code=403,
            detail=f"Awaiting review from {required_role}"
        )

    decision = decision.strip().upper()
    comment = (comment or "").strip()

    if decision not in ("APPROVE", "REJECT"):
        raise HTTPException(
            status_code=400,
            detail="Decision must be APPROVE or REJECT"
        )

    if decision == "REJECT" and not comment:
        raise HTTPException(
            status_code=400,
            detail="A rejection comment is mandatory"
        )

    if len(comment) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Comment exceeds 2000 characters"
        )

    if (
        decision == "APPROVE"
        and version.compliance_findings
        and not comment
    ):
        raise HTTPException(
            status_code=400,
            detail="A comment is required when approving artwork with compliance findings"
        )

    now = utc_now()

    duration = max(
        0,
        int(
            (now - version.stage_started_at)
            .total_seconds()
        )
    )

    review = ReviewDecision(
        version_id=version.id,
        reviewer_id=user.id,
        stage=version.current_stage,
        reviewer_role=user.role,
        decision=decision,
        comment=comment,
        duration_seconds=duration,
        decided_at=now
    )

    db.add(review)

    add_audit_event(
        db,
        artwork.id,
        version.id,
        user.id,
        "REVIEW_" + decision,
        {
            "role": user.role,
            "stage": version.current_stage,
            "comment": comment,
            "duration_seconds": duration
        }
    )

    if decision == "REJECT":

        version.status = "REJECTED"
        version.completed_at = now
        version.stage_started_at = None

    else:

        version.current_stage += 1

        if version.current_stage == len(REVIEW_ROLES):

            previous_ready_versions = db.query(
                ArtworkVersion
            ).filter(
                ArtworkVersion.artwork_id == artwork.id,
                ArtworkVersion.id != version.id,
                ArtworkVersion.status == "READY_FOR_PRINT"
            ).all()

            for old_version in previous_ready_versions:

                old_version.status = "SUPERSEDED"

                add_audit_event(
                    db,
                    artwork.id,
                    old_version.id,
                    user.id,
                    "VERSION_SUPERSEDED",
                    {
                        "replacement_version": version.version_number
                    }
                )

            db.flush()

            version.status = "READY_FOR_PRINT"
            version.completed_at = now
            version.stage_started_at = None

            add_audit_event(
                db,
                artwork.id,
                version.id,
                user.id,
                "READY_FOR_PRINT",
                {
                    "version_number": version.version_number,
                    "total_approvals": len(REVIEW_ROLES)
                }
            )

        else:

            version.stage_started_at = now

    db.commit()

    return version